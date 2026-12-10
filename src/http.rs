//! Shared HTTP client configuration for the SDK's outbound requests.
//!
//! Every client the SDK builds (Integrity Service, notary, auth service signer)
//! starts from [`client_builder`], so they all send the same `User-Agent` and
//! time out the same way.

use std::time::Duration;

use integrity::signer::SignerType;

/// Default overall request timeout, in seconds.
const DEFAULT_REQUEST_TIMEOUT_SECS: u64 = 300;
/// Timeout for establishing a TCP/TLS connection.
const CONNECT_TIMEOUT: Duration = Duration::from_secs(10);

/// `User-Agent` sent on every SDK request.
pub(crate) const USER_AGENT: &str = "eqty-sdk-python";

/// Builder for every SDK HTTP client.
///
/// Sets the SDK `User-Agent`, a 10 s connect timeout, and a per-request timeout
/// of `EQTY_HTTP_TIMEOUT_SECS` seconds (default 300) so a stalled server can't
/// hang a call forever. Callers add anything specific to their service.
pub(crate) fn client_builder() -> reqwest::ClientBuilder {
    reqwest::Client::builder()
        .user_agent(USER_AGENT)
        .connect_timeout(CONNECT_TIMEOUT)
        .timeout(request_timeout())
}

/// A client from [`client_builder`] with no further configuration.
pub(crate) fn client() -> reqwest::Client {
    client_builder().build().expect("SDK HTTP client")
}

/// Per-request timeout: `EQTY_HTTP_TIMEOUT_SECS` seconds, or 300 by default.
pub(crate) fn request_timeout() -> Duration {
    let secs = std::env::var("EQTY_HTTP_TIMEOUT_SECS")
        .ok()
        .and_then(|v| v.trim().parse::<u64>().ok())
        .filter(|&s| s > 0)
        .unwrap_or(DEFAULT_REQUEST_TIMEOUT_SECS);
    Duration::from_secs(secs)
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
