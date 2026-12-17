use std::collections::HashMap;

use anyhow::{Context as _, Result};
use base64::engine::{general_purpose::STANDARD as BASE64, Engine};
use integrity::{
    cid::{get_multicodec, multicodec},
    lineage::models::statements::{Statement, StatementTrait},
    service_client::{BlobBatchEntry, Client, GraphRegistration, GraphStatus},
};
use pyo3::prelude::*;
use uuid::Uuid;

use crate::Context;

/// Service for connecting to the Integrity Service API.
#[derive(Debug, Clone)]
#[pyclass(from_py_object)]
pub struct Service {
    /// Base URL path for the API (e.g., <https://api.example.com>).
    #[pyo3(get)]
    pub base_path: String,
    /// Client for the Integrity Service API.
    pub client: Client,
}

#[pymethods]
impl Service {
    #[staticmethod]
    #[pyo3(signature = (url, api_key=None))]
    /// Creates a service client using the provided URL and API key.
    pub fn new(url: String, api_key: Option<String>) -> Self {
        let token = if let Some(key) = api_key {
            key
        } else {
            std::env::var("EQTY_API_KEY").expect(
                "The api key must be passed to Service.new(), or set in the env var 'EQTY_API_KEY'",
            )
        };

        Service {
            client: Client::new(url.clone(), Some(token)),
            base_path: url,
        }
    }
}

impl Service {
    /// Registers statements with the Integrity Service for the given graph.
    pub async fn register_statements(
        &self,
        graph_id: Uuid,
        statements: Vec<Statement>,
    ) -> Result<()> {
        log::info!(
            "Registering {} statements to {} with graph_id {graph_id:?}",
            statements.len(),
            self.base_path
        );

        if use_batch_register() {
            self.client
                .create_statement_batch(graph_id, &statements)
                .await?;
            return Ok(());
        }

        for statement in statements {
            let statement_id = statement.get_id();
            log::debug!("Registering statement: {statement_id:?}");

            let result = self
                .client
                .create_statement(graph_id, &statement)
                .await
                .with_context(|| format!("Error registering {statement_id:?}"))
                .inspect_err(|e| log::error!("{e:#}"))?;
            log::info!("Registered {statement_id:?} JCS CID {:?}", result.jcs_cid);
        }
        Ok(())
    }

    /// Registers a list of graphs with the Integrity Service.
    pub async fn register_graphs(&self, graphs: Vec<Context>) -> Result<()> {
        log::info!("Registering graph tree");
        for graph in graphs {
            log::debug!("Registering graph {}", graph.id);
            let registration = GraphRegistration {
                graph_id: graph.id,
                name: graph.name,
                parent_id: graph.parent,
            };
            match self.client.create_graph(&registration).await? {
                GraphStatus::Created => log::info!("Graph {} created successfully", graph.id),
                GraphStatus::AlreadyRegistered => {
                    log::warn!("Graph {} is already registered", graph.id)
                }
            }
        }
        Ok(())
    }

    /// Registers blobs (by CID) with the Integrity Service.
    pub async fn register_blobs(&self, blob_map: HashMap<String, String>) -> Result<()> {
        if use_batch_register() {
            let mut batch = Vec::with_capacity(blob_map.len());
            for (cid, blob) in blob_map {
                let multicodec_code = get_multicodec(&cid)?;
                batch.push(BlobBatchEntry {
                    blob,
                    cid,
                    multicodec_code,
                });
            }
            self.client.put_blob_batch(&batch).await?;
            return Ok(());
        }

        for (cid, blob) in blob_map {
            let multicodec = get_multicodec(&cid)?;

            let decoded_blob = BASE64.decode(blob)?;

            if multicodec == multicodec::JSON_JCS {
                let blob = String::from_utf8(decoded_blob.clone())?;
                log::debug!("Registering jsc blob: {blob}. CID {cid}");
                let json = serde_json::from_slice(&decoded_blob)?;
                self.client.put_jcs(&json).await?;
            } else {
                self.client.put_blob(decoded_blob, multicodec).await?;
            }
        }
        Ok(())
    }
}

fn use_batch_register() -> bool {
    match std::env::var("EQTY_BATCH_REGISTER") {
        Ok(val) => matches!(
            val.trim().to_ascii_lowercase().as_str(),
            "1" | "true" | "yes" | "on"
        ),
        Err(_) => false,
    }
}
