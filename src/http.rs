//! Shared HTTP client configuration for the SDK's outbound requests.
//!
//! Every client the SDK builds (Integrity Service, notary, auth service signer)
//! starts from [`client_builder`], so they all send the same `User-Agent`.

use std::sync::OnceLock;

use integrity::signer::SignerType;
use pyo3::prelude::*;

/// Product name at the start of the SDK `User-Agent`.
const PRODUCT: &str = "eqty-sdk-python";

/// `User-Agent` sent on every SDK request, set once by [`init_user_agent`].
static USER_AGENT: OnceLock<String> = OnceLock::new();

/// Sets the SDK `User-Agent` to `eqty-sdk-python/<version>`, where `<version>`
/// is the installed `eqty_sdk` package version.
///
/// Called at module import, before any client is built. The Rust crate version
/// is always `0.0.0` (releases only stamp `pyproject.toml`), so the version is
/// read from the Python package metadata. It falls back to `unknown`.
pub(crate) fn init_user_agent(py: Python<'_>) {
    let version = py
        .import("importlib.metadata")
        .and_then(|m| m.call_method1("version", ("eqty_sdk",)))
        .and_then(|v| v.extract::<String>())
        .unwrap_or_else(|_| "unknown".to_owned());
    let _ = USER_AGENT.set(format_user_agent(&version));
}

fn format_user_agent(version: &str) -> String {
    format!("{PRODUCT}/{version}")
}

/// `User-Agent` sent on every SDK request: `eqty-sdk-python/<version>`.
pub(crate) fn user_agent() -> &'static str {
    USER_AGENT.get_or_init(|| format_user_agent("unknown"))
}

/// Builder for every SDK HTTP client.
///
/// Sets the SDK `User-Agent`. Callers add anything specific to their service.
pub(crate) fn client_builder() -> reqwest::ClientBuilder {
    reqwest::Client::builder().user_agent(user_agent())
}

/// A client from [`client_builder`] with no further configuration.
pub(crate) fn client() -> reqwest::Client {
    client_builder().build().expect("SDK HTTP client")
}

/// Headers for the notary signer's requests.
///
/// `VCompNotarySigner` builds its own clients inside the `integrity` crate and
/// takes no client from the caller, so the `User-Agent` goes in through its
/// per-request extra headers instead.
pub(crate) fn notary_signer_headers() -> Vec<(String, String)> {
    vec![(
        reqwest::header::USER_AGENT.to_string(),
        user_agent().to_owned(),
    )]
}

/// Points a signer's outbound requests at the SDK HTTP configuration.
///
/// The client and headers are not serialized, so a signer loaded from disk
/// comes back with library defaults; apply this before using it.
pub(crate) fn with_sdk_http(signer: SignerType) -> SignerType {
    match signer {
        SignerType::AuthService(mut s) => {
            s.client = Some(client());
            SignerType::AuthService(s)
        }
        SignerType::VCompNotarySigner(mut s) => {
            s.extra_headers = Some(notary_signer_headers);
            SignerType::VCompNotarySigner(s)
        }
        other => other,
    }
}

/// Local HTTP server for checking what SDK requests send.
#[cfg(test)]
pub(crate) mod test_server {
    use std::collections::HashMap;

    use tokio::{
        io::{AsyncReadExt, AsyncWriteExt},
        net::{TcpListener, TcpStream},
        task::JoinHandle,
    };

    /// Request line and headers (names lowercased) of a captured request.
    pub(crate) struct CapturedRequest {
        pub(crate) request_line: String,
        pub(crate) headers: HashMap<String, String>,
    }

    /// What a [`serve`] run saw.
    pub(crate) struct Served {
        /// TCP connections the client opened.
        pub(crate) connections: usize,
        /// Requests received, in order.
        pub(crate) requests: Vec<CapturedRequest>,
    }

    /// Serves `count` requests, answering each with 200 and `response_body` as JSON.
    ///
    /// Connections are kept alive, so a client that reuses its connection sends
    /// every request over one. Returns the base URL and a handle that yields
    /// what was served once `count` requests have arrived.
    pub(crate) async fn serve(
        response_body: &'static str,
        count: usize,
    ) -> (String, JoinHandle<Served>) {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let base_url = format!("http://{}", listener.local_addr().unwrap());

        let handle = tokio::spawn(async move {
            let mut served = Served {
                connections: 0,
                requests: Vec::new(),
            };
            while served.requests.len() < count {
                let (mut socket, _) = listener.accept().await.unwrap();
                served.connections += 1;
                let mut buf = Vec::new();
                while served.requests.len() < count {
                    let Some(request) = read_request(&mut socket, &mut buf).await else {
                        break; // client closed this connection
                    };
                    served.requests.push(request);
                    let response = format!(
                        "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\
                         Content-Length: {}\r\n\r\n{response_body}",
                        response_body.len()
                    );
                    socket.write_all(response.as_bytes()).await.unwrap();
                }
            }
            served
        });

        (base_url, handle)
    }

    /// Serves one request and yields it. See [`serve`].
    pub(crate) async fn capture_one(
        response_body: &'static str,
    ) -> (String, JoinHandle<CapturedRequest>) {
        let (url, server) = serve(response_body, 1).await;
        let handle = tokio::spawn(async move { server.await.unwrap().requests.remove(0) });
        (url, handle)
    }

    /// Reads one request from `socket`, keeping any bytes past it in `buf`.
    /// Returns `None` if the client closes the connection before a request starts.
    async fn read_request(socket: &mut TcpStream, buf: &mut Vec<u8>) -> Option<CapturedRequest> {
        let mut chunk = [0u8; 4096];
        let head_end = loop {
            if let Some(i) = buf.windows(4).position(|w| w == b"\r\n\r\n") {
                break i;
            }
            let n = socket.read(&mut chunk).await.unwrap();
            if n == 0 {
                assert!(buf.is_empty(), "connection closed mid-request");
                return None;
            }
            buf.extend_from_slice(&chunk[..n]);
        };

        let head = String::from_utf8(buf[..head_end].to_vec()).unwrap();
        let mut lines = head.split("\r\n");
        let request_line = lines.next().unwrap().to_owned();
        let headers: HashMap<String, String> = lines
            .filter_map(|line| line.split_once(':'))
            .map(|(k, v)| (k.trim().to_ascii_lowercase(), v.trim().to_owned()))
            .collect();

        // Drain the body so the next request starts at the front of `buf`.
        let body_len: usize = headers
            .get("content-length")
            .map_or(0, |v| v.parse().unwrap());
        let request_len = head_end + 4 + body_len;
        while buf.len() < request_len {
            let n = socket.read(&mut chunk).await.unwrap();
            assert!(n > 0, "connection closed before body ended");
            buf.extend_from_slice(&chunk[..n]);
        }
        buf.drain(..request_len);

        Some(CapturedRequest {
            request_line,
            headers,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn notary_signer_headers_carry_user_agent() {
        assert_eq!(
            notary_signer_headers(),
            vec![("user-agent".to_owned(), user_agent().to_owned())]
        );
    }

    #[test]
    fn user_agent_carries_product_and_version() {
        assert_eq!(format_user_agent("2.6.0"), "eqty-sdk-python/2.6.0");
        assert!(user_agent().starts_with("eqty-sdk-python/"));
    }
}
