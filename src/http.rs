//! Shared HTTP client configuration for the SDK's outbound requests.
//!
//! Every client the SDK builds (Integrity Service, notary, auth service signer)
//! starts from [`client_builder`], so they all send the same `User-Agent`.

use integrity::signer::SignerType;

/// `User-Agent` sent on every SDK request.
pub(crate) const USER_AGENT: &str = "eqty-sdk-python";

/// Builder for every SDK HTTP client.
///
/// Sets the SDK `User-Agent`. Callers add anything specific to their service.
pub(crate) fn client_builder() -> reqwest::ClientBuilder {
    reqwest::Client::builder().user_agent(USER_AGENT)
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
        USER_AGENT.to_owned(),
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

/// One-shot local HTTP server for checking the headers SDK requests send.
#[cfg(test)]
pub(crate) mod test_server {
    use std::collections::HashMap;

    use tokio::{
        io::{AsyncReadExt, AsyncWriteExt},
        net::TcpListener,
        task::JoinHandle,
    };

    /// Request line and headers (names lowercased) of a captured request.
    pub(crate) struct CapturedRequest {
        pub(crate) request_line: String,
        pub(crate) headers: HashMap<String, String>,
    }

    /// Serves one request, answering 200 with `response_body` as JSON.
    ///
    /// Returns the server's base URL and a handle that yields the request.
    pub(crate) async fn capture_one(
        response_body: &'static str,
    ) -> (String, JoinHandle<CapturedRequest>) {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let base_url = format!("http://{}", listener.local_addr().unwrap());

        let handle = tokio::spawn(async move {
            let (mut socket, _) = listener.accept().await.unwrap();

            let mut buf = Vec::new();
            let mut chunk = [0u8; 4096];
            let head_end = loop {
                let n = socket.read(&mut chunk).await.unwrap();
                assert!(n > 0, "connection closed before headers ended");
                buf.extend_from_slice(&chunk[..n]);
                if let Some(i) = buf.windows(4).position(|w| w == b"\r\n\r\n") {
                    break i;
                }
            };

            let head = String::from_utf8(buf[..head_end].to_vec()).unwrap();
            let mut lines = head.split("\r\n");
            let request_line = lines.next().unwrap().to_owned();
            let headers: HashMap<String, String> = lines
                .filter_map(|line| line.split_once(':'))
                .map(|(k, v)| (k.trim().to_ascii_lowercase(), v.trim().to_owned()))
                .collect();

            // Drain the body so the client sees a complete exchange.
            let body_len: usize = headers
                .get("content-length")
                .map_or(0, |v| v.parse().unwrap());
            let mut body_read = buf.len() - (head_end + 4);
            while body_read < body_len {
                let n = socket.read(&mut chunk).await.unwrap();
                assert!(n > 0, "connection closed before body ended");
                body_read += n;
            }

            let response = format!(
                "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\
                 Content-Length: {}\r\nConnection: close\r\n\r\n{response_body}",
                response_body.len()
            );
            socket.write_all(response.as_bytes()).await.unwrap();
            socket.shutdown().await.unwrap();

            CapturedRequest {
                request_line,
                headers,
            }
        });

        (base_url, handle)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn notary_signer_headers_carry_user_agent() {
        assert_eq!(
            notary_signer_headers(),
            vec![("user-agent".to_owned(), USER_AGENT.to_owned())]
        );
    }
}
