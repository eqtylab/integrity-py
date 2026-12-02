use integrity::lineage::models::statements::{GovernanceStatement, Statement};
use pyo3::{pyfunction, PyResult, Python};

use crate::{
    config::register_statement_with_vc, resolve_skip_proof, resolve_timestamp, with_cfg, Context,
    CID,
};

/// Registers a governance statement that links `subject` to `document`, the CID of a
/// governance document such as a finalized `Declaration`.
#[pyfunction]
#[pyo3(signature = (subject, document, *, _skip_proof=None, context=None))]
pub fn add_governance_statement(
    py: Python,
    subject: String,
    document: String,
    _skip_proof: Option<bool>,
    context: Option<Context>,
) -> PyResult<Vec<CID>> {
    let timestamp = resolve_timestamp(None);
    let skip_proof = resolve_skip_proof(_skip_proof);

    with_cfg!(py, |ctx| {
        let graph_id = ctx.resolve_graph_id(context);
        let registered_by = ctx.clone().get_active_signer_did_key()?;

        let statement = Statement::GovernanceRegistration(
            GovernanceStatement::create(subject, document, registered_by, timestamp.clone())
                .await?,
        );

        Ok(register_statement_with_vc(&ctx, statement, graph_id, timestamp, skip_proof).await?)
    })
}
