"""Type stubs for the eqty_sdk._rust module."""

import eqty_sdk
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, TypedDict, Union
from datetime import datetime
import uuid
from os import PathLike

class VcVerification(TypedDict):
    """What `verify_vc_detailed` returns."""

    valid: bool
    reason: Optional[str]
    detail: Optional[str]
    at_applied: bool

def init(
    default_context: Optional[Context] = None, *, custom_dir: Optional[PathLike[str]] = None
) -> Config:
    """Initializes the sdk config. Must be called before setting individual config values"""
    ...

def get_cid_for_bytes(data: bytes, _store: Optional[bool] = None) -> CID:
    """Calculates and returns the CID for the provided bytes."""
    ...

def get_cid_for_json(json: str, _store: Optional[bool] = None) -> CID:
    """Calculates and returns the JCS CID for the provided JSON string."""
    ...

def get_cid_for_path(path: PathLike[str], _store: Optional[bool] = None) -> CID:
    """Resolves the provided path and reads the file or directory to calculate the CID. The path is saved to the blob store if the store flag is set"""
    ...

def purge_statement_store() -> None:
    """Purges all statemetns from the store."""
    ...

def purge_blob_store() -> None:
    """Purges all blobs from the blob store."""
    ...

def verify_statement(statement_json: str, contexts: Optional[Dict[str, Any]] = None) -> bool:
    """Verifies that a lineage statement's content still hashes to its `@id`.  Canonicalizes the statement as JSON-LD, recomputes its BLAKE3 RDFC CID and compares it with the `@id` the statement carries. Returns `False` when they differ, meaning the statement was modified after it was created.  `contexts` maps a JSON-LD context URI to its context document, for contexts this build does not embed. Values may be dicts or JSON strings, so a manifest's `contexts` field can be passed straight through. Note that a supplied context takes precedence over an embedded one of the same URI.  Runs fully offline. A context that is neither embedded nor supplied raises rather than being fetched.  A `True` result means every field the statement's `@context` defines is unmodified. It does not mean the bytes are unmodified: the identifier commits to the statement's canonicalized RDF, and JSON-LD expansion drops keys the context does not define.  Raises `ValueError` if the statement is not a JSON object or has no string `@id`, and `RuntimeError` if a context cannot be resolved."""
    ...

def verify_vc(
    vc_json: str,
    statement_id: Optional[str] = None,
    contexts: Optional[Dict[str, Any]] = None,
    at: Optional[Union[str, datetime]] = None,
) -> bool:
    """Verifies a W3C Verifiable Credential's proof offline.  When `statement_id` is given, also checks that the credential's `credentialSubject.id` is that statement. A valid signature over some other subject says nothing about the statement in hand.  Returns `False` when the credential does not verify or is bound to a different subject. Raises `ValueError` when the input is not a credential, meaning it is not JSON, has no `credentialSubject`, or has more than one subject. Raises `RuntimeError` when the credential's DID method would need network access: only `did:key`, `did:jwk` and `did:pkh` resolve offline.  Checks the cryptographic proof only. Revocation and suspension live in the credential's status list, which is fetched over the network and is not consulted here.  `contexts` maps a JSON-LD context URI to its context document, for contexts this build does not embed. Values may be dicts or JSON strings, so a manifest's `contexts` field can be passed straight through. Note that a supplied context takes precedence over an embedded one of the same URI.  Runs fully offline. Verifying a credential re-expands it, so a context that is neither embedded nor supplied is never fetched — it reports `False`, alongside the other reasons a proof may not check out.  `at`, an RFC 3339 timestamp or a timezone-aware `datetime`, judges the credential's `validFrom` and `validUntil` at that moment instead of now. Those dates are checked before the proof, so without it a credential that has since expired returns `False` with its signature never checked. Pass a time inside its validity period, such as the proof's `created` when that falls inside it, to learn whether it was genuinely signed and in force then. `at` has no effect on credentials with `issuanceDate`: they are checked by an older verifier that always judges dates at the current time, so the result is the same as without `at`. `verify_vc_detailed` reports this as `at_applied: False`. Raises `ValueError` if `at` is a string that is not an RFC 3339 timestamp or a naive `datetime`, and `TypeError` if it is neither a string nor a `datetime`."""
    ...

def verify_vc_detailed(
    vc_json: str,
    statement_id: Optional[str] = None,
    contexts: Optional[Dict[str, Any]] = None,
    at: Optional[Union[str, datetime]] = None,
) -> VcVerification:
    """Verifies a W3C Verifiable Credential's proof offline, and says why when it does not verify.  Takes the same arguments as `verify_vc` and raises in the same cases. Returns a dict: `valid` (bool), `reason` (None when valid, otherwise a code), `detail` (the verifier's message, or None) and `at_applied` (bool). `at_applied` says whether the credential's dates were judged at `at` (or now, without `at`). It is False when the credential was never checked (`malformed`, `subject_mismatch`, or `unverifiable` when verification failed for an internal reason before any check), and when `at` was given but the credential has `issuanceDate`: its verifier judges dates only now, so `valid: True` then means valid now, not at `at`.  Every reason is a rejection, never "not checked": a credential's suite, contexts, key and shape are part of it, so an altered credential can produce any of these codes. The reason codes are:  - `expired`, `not_yet_valid`: the credential's `validUntil` / `validFrom` excludes the time it was judged at (now, or `at`). Its signature was not checked, because dates are validated first; verify again with `at` inside its validity period to check it. - `invalid_signature`: the signature does not verify under the issuer's key. - `missing_proof`: the credential has no proof. - `invalid_proof`: the proof does not fit the key or algorithm it names. - `malformed`: the credential does not parse as a credential (for example a signature that is not a JWS), or its JSON-LD does not expand. - `invalid_claims`: another claim failed validation. - `subject_mismatch`: the credential is about a subject other than `statement_id`. - `unsupported_suite`: the proof's cryptographic suite is not one this build verifies, so the proof could not be completed. - `unresolved_context`: a JSON-LD context the credential names is neither embedded nor supplied in `contexts`, so it did not load. - `unresolved_key`: the issuer's DID did not resolve, or its document has no such key. - `unverifiable`: the proof could not be completed, for a reason none of the above names. - `legacy_rejected`: a credential with `issuanceDate` failed the legacy verifier."""
    ...

class CID:
    """A simple wrapper around a content identifier (CID) string.  Provides a typed wrapper for CID strings with property access and string conversion."""
    @property
    def cid(self) -> str:
        """The formatted CID string."""
        ...

    def __init__(self, cid: str) -> None:
        """Creates a new CID, ensuring it is prefixed with `urn:cid:`."""
        ...

    def __str__(self) -> str: ...
    def __repr__(self) -> str: ...
    def __len__(self) -> int: ...
    def __getitem__(self, index: Any) -> str: ...
    def startswith(self, prefix: str) -> bool:
        """Whether the CID string, `urn:cid:` included, starts with `prefix`."""
        ...

    def __eq__(self, other: Any) -> bool: ...

class Config:
    """Global application config containing configuration and state.  The config stores application-wide settings including storage directories, hashing preferences, and file filtering rules."""
    def set_hashing_config(
        self, multithread: Optional[bool] = None, memory_map: Optional[bool] = None
    ) -> Config:
        """Updates hashing behavior used when computing CIDs.  - `multithread`: Enable multithreaded hashing. - `memory_map`: Enable memory-mapped file reads where supported.  Returns the updated config instance."""
        ...

    def set_cid_ignore_rules(
        self,
        include_hidden_files: Optional[bool] = None,
        gitignore: Optional[bool] = None,
        include_symlinks: Optional[bool] = None,
    ) -> Config:
        """Updates the directory ignore rules used when computing CIDs.  - `include_hidden_files`: Include hidden files in directory hashing. - `gitignore`: Respect `.gitignore` rules while hashing directories. - `include_symlinks`: Include symlinks in directory hashing.  Returns the updated config instance."""
        ...

    def set_store_all_blobs(self, value: bool) -> Config:
        """Sets whether blobs should be persisted automatically when computing CIDs.  Returns the updated config instance."""
        ...

    def get_default_context(self) -> Context:
        """Returns the default context used when no context is supplied explicitly."""
        ...

class Context:
    """A structure for organizing related statements hierarchically in the database.  Graph context groups statements together with optional parent-child relationships, enabling organizational structure for lineage graphs."""
    @property
    def id(self) -> uuid.UUID:
        """Unique identifier"""
        ...

    @property
    def name(self) -> str:
        """Human-readable name"""
        ...

    @property
    def parent(self) -> Optional[uuid.UUID]:
        """Optional parent ID for hierarchical organization"""
        ...

    @staticmethod
    def new(name: str) -> Context:
        """Creates a new root context with the given name.  Use this to start a new local lineage graph that does not have a parent context. If the global config is initialized, the context is persisted to sqlite immediately and can be used as the default context for subsequent asset and computation registration."""
        ...

    @staticmethod
    def with_parent(parent: Context) -> ContextFactory:
        """Returns a factory that creates contexts with the provided parent."""
        ...

    @staticmethod
    def from_uuid(project_id: uuid.UUID) -> Context:
        """Creates a new context with the given uuid."""
        ...

    def register(
        self,
        service: Service,
        *,
        delete_blobs: Optional[bool] = None,
        delete_statements: Optional[bool] = None,
    ) -> None:
        """Registers this context, its ancestors, statements, and blobs with a service.  Set `delete_blobs` to remove the locally stored blobs uploaded for this registration, `delete_statements` to remove this context's local statement records, or both to remove both after a successful registration. Cleanup is only attempted after all registration requests succeed. `delete_blobs` does not check whether another local context also references a blob."""
        ...

    def delete_tree(self) -> None:
        """Deletes this context, all descendant contexts, and their local statements.  Statements still linked to another context are kept, and so are their credentials. This only removes local context and statement records; it does not delete blobs from the local blob store. Use this when the context hierarchy is no longer needed locally."""
        ...

    def delete(self) -> None:
        """Deletes this context and its local statements.  Statements still linked to another context are kept, and so are their credentials. Raises an error if this context has child contexts. Use `delete_tree()` to delete a context together with its descendants. This does not delete blobs from the local blob store."""
        ...

    def export(self, path: PathLike[str]) -> None:
        """Exports this context's statements and blobs to a manifest JSON file."""
        ...

    def import_manifest(self, path: PathLike[str]) -> None:
        """Imports the statements and blobs from a manifest file to this context."""
        ...

    def __str__(self) -> str: ...

class ContextFactory:
    """Factory for creating contexts with an optional parent."""
    def new(self, name: str) -> Context:
        """Creates a new context using the factory's parent if set."""
        ...

class DID:
    """DID object"""
    @property
    def did(self) -> str:
        """DID string used for registration."""
        ...

    def __init__(self, did: str, **kwargs: Any) -> None:
        """Registers `did` in the default context with a DID statement, and a metadata statement holding the keyword arguments as JSON."""
        ...

    @staticmethod
    def from_signer(signer: Signer, **kwargs: Any) -> DID:
        """Registers the DID key of `signer`, a saved signer, as the constructor does. For a notary signer, registers the notary's own credentials in place of the DID statement. Raises `ValueError` if no signer of that name is saved."""
        ...

    @staticmethod
    def from_did_string(did: str, **kwargs: Any) -> DID:
        """The same as the constructor."""
        ...

class Entity:
    """Represents an unhashed entity with a UUID identifier.  Entities are used to represent objects that don't have a content-based identifier (CID) but need a unique identifier for tracking purposes."""
    @property
    def uuid(self) -> str: ...
    def __init__(self, uuid: str) -> None:
        """Create a new Entity with the given UUID string."""
        ...

    @staticmethod
    def generate() -> Entity:
        """Create a new Entity with a randomly generated UUID."""
        ...

    @staticmethod
    def from_uuid(uuid: str) -> Entity:
        """Create an Entity from a UUID string."""
        ...

    def __str__(self) -> str: ...
    def __repr__(self) -> str: ...

class PyAssociationType:
    Certifies: PyAssociationType
    """Indicates the subject certifies the association target."""
    Includes: PyAssociationType
    """Indicates the subject includes the association target."""
    IsInstanceOf: PyAssociationType
    """Indicates the subject is an instance of the association target."""

class SIGNER_ALGORITHMS:
    """Supported signer algorithm identifiers."""

    ED25519: SIGNER_ALGORITHMS
    """Ed25519 signature algorithm."""
    SECP256K1: SIGNER_ALGORITHMS
    """Secp256k1 signature algorithm."""
    SECP256R1: SIGNER_ALGORITHMS
    """Secp256r1 (P-256) signature algorithm."""

class Service:
    """Service for connecting to the Integrity Service API."""
    @property
    def base_path(self) -> str:
        """Base URL path for the API (e.g., <https://api.example.com>)."""
        ...

    @staticmethod
    def new(url: str, api_key: Optional[str] = None) -> Service:
        """Creates a service client using the provided URL and API key."""
        ...

class Signer:
    """Python-exposed signer information.  Contains the name and DID key of a cryptographic signer."""
    @property
    def name(self) -> str:
        """Returns the human-readable name of the signer.  # Returns * `&str` - The signer's name"""
        ...

    @property
    def did_key(self) -> str:
        """Returns the DID key of the signer.  # Returns * `&str` - The signer's DID key string"""
        ...

    def __init__(self, name: str, did_key: str) -> None:
        """Makes a signer handle from a name and DID key, without creating or loading a key. To create or load a signer, use `Signer.new`, `Signer.load` or `Signer.load_or_create`."""
        ...

    @staticmethod
    def new(
        algorithm: Optional[SIGNER_ALGORITHMS] = None,
        name: Optional[str] = None,
        _load_if_exists: Optional[bool] = None,
    ) -> Signer:
        """Creates a new local signer and persists it to disk.  Use this when you want the SDK to generate a fresh signing key for the current workflow. The returned signer can be passed to `set_active_signer(...)` so higher-level SDK operations emit signed statements and attestations automatically.  If `name` is provided, the signer is stored under that name; creating a second signer under a name that already exists raises `ValueError`. To reuse a persisted signer instead, use `Signer.load_or_create(...)`. If no algorithm is provided, Ed25519 is used."""
        ...

    @staticmethod
    def load(name: str) -> Signer:
        """Loads a signer that was previously persisted under `name`.  Raises `LookupError` if no such signer exists. Use `Signer.load_or_create(...)` to create one when it is missing.  This works for any persisted signer regardless of how it was created, including `auth_service` and `vcomp_notary` signers."""
        ...

    @staticmethod
    def load_or_create(name: str, algorithm: Optional[SIGNER_ALGORITHMS] = None) -> Signer:
        """Loads the signer named `name`, generating and persisting one if it does not exist yet.  This is idempotent, so it is the right call for a script that runs more than once: the first run generates a key, later runs reuse it and keep a stable DID. If no algorithm is provided, Ed25519 is used. The algorithm is ignored when an existing signer is loaded."""
        ...

    @staticmethod
    def vcomp_notary(
        url: Optional[str] = None,
        name: Optional[str] = None,
        _load_if_exists: Optional[bool] = None,
    ) -> Signer:
        """Creates a VComp notary signer and persists it to disk.  If `name` is provided, the signer is stored under that name. When `_load_if_exists=True`, an existing signer with the same name is loaded instead of creating a new remote signer configuration."""
        ...

    @staticmethod
    def auth_service(
        url: str, name: Optional[str] = None, _load_if_exists: Optional[bool] = None
    ) -> Signer:
        """Creates an Auth Service signer and persists it to disk.  Requires the `EQTY_API_KEY` environment variable to be set. If `name` is provided, the signer is stored under that name. When `_load_if_exists=True`, an existing signer with the same name is loaded instead of creating a new remote signer configuration."""
        ...

    @staticmethod
    def from_private_key(
        algorithm: SIGNER_ALGORITHMS,
        private_key: str,
        name: Optional[str] = None,
        _load_if_exists: Optional[bool] = None,
    ) -> Signer:
        """Imports a signer from a base64-encoded private key and persists it.  Use this when you already have key material that should be reused by the SDK instead of generating a fresh signer with `Signer.new(...)`. The `algorithm` must match the provided private key bytes.  If `name` is provided, the signer is stored under that name. When `_load_if_exists=True`, an existing signer with the same name is loaded instead of importing the provided private key."""
        ...

class UUID:
    """A simple wrapper around a UUID string.  Provides a typed wrapper for UUID strings with property access and string conversion."""
    @property
    def uuid(self) -> str:
        """The formatted UUID string."""
        ...

    def __init__(self, uuid: str) -> None:
        """Creates a new UUID, ensuring it is prefixed with `urn:uuid:`."""
        ...

    def __str__(self) -> str: ...
    def __repr__(self) -> str: ...
    def __len__(self) -> int: ...
    def __getitem__(self, index: Any) -> str: ...
    def startswith(self, prefix: str) -> bool:
        """Whether the UUID string, `urn:uuid:` included, starts with `prefix`."""
        ...

    def __eq__(self, other: Any) -> bool: ...

_CID = CID
_Config = Config
_Context = Context
_ContextFactory = ContextFactory
_DID = DID
_Entity = Entity
_PyAssociationType = PyAssociationType
_SIGNER_ALGORITHMS = SIGNER_ALGORITHMS
_Service = Service
_Signer = Signer
_UUID = UUID

# Entity module
class entity:
    Entity: type[Entity]

    @staticmethod
    def create_entity(
        metadata_json: str,
        _skip_proof: Optional[bool] = None,
        timestamp: Optional[str] = None,
        context: Optional[_Context] = None,
    ) -> Tuple[_Entity, Any]:
        """Creates a new Entity with a random UUID, registers entity and metadata statements.  # Arguments * `metadata_json` - JSON string containing metadata to associate with the entity * `_skip_proof` - If true, skip creating a VC statement * `timestamp` - Optional timestamp for statements * `context` - Optional Context to register statements to  # Returns Tuple of (Entity, list of statement IDs)"""
        ...

    @staticmethod
    def create_entity_from_uuid(
        uuid: str,
        metadata_json: str,
        _skip_proof: Optional[bool] = None,
        timestamp: Optional[str] = None,
        context: Optional[_Context] = None,
    ) -> Tuple[_Entity, Any]:
        """Creates an Entity from an existing UUID, registers entity and metadata statements.  # Arguments * `uuid` - UUID string for the entity * `metadata_json` - JSON string containing metadata to associate with the entity * `_skip_proof` - If true, skip creating a VC statement * `timestamp` - Optional timestamp for statements * `context` - Optional Context to register statements to  # Returns Tuple of (Entity, list of statement IDs)"""
        ...

# Signer module
class signer:
    Signer: type[Signer]
    SIGNER_ALGORITHMS: type[SIGNER_ALGORITHMS]

    @staticmethod
    def set_active_signer(signer: _Signer) -> None:
        """Sets the active signer from a signer instance.  # Arguments * `signer` - Signer instance"""
        ...

    @staticmethod
    def get_active_signer_did_key() -> str:
        """Returns the DID key of the currently active signer."""
        ...

# Statements module
class statements:
    PyAssociationType: type[PyAssociationType]

    @staticmethod
    def add_association_statement(
        subject: str,
        association: List[str],
        association_type: _PyAssociationType,
        *,
        _skip_proof: Optional[bool] = None,
        context: Optional[_Context] = None,
    ) -> List[_CID]:
        """Registers an association statement: `subject` relates to each CID in `association` in the way `association_type` names."""
        ...

    @staticmethod
    def add_computation_statement(
        inputs: List[_CID],
        outputs: List[_CID],
        computation: Optional[_CID] = None,
        *,
        operated_by: Optional[str] = None,
        executed_on: Optional[str] = None,
        _skip_proof: Optional[bool] = None,
        context: Optional[_Context] = None,
    ) -> List[_CID]:
        """Registers a computation statement that links the `inputs` CIDs to the `outputs` CIDs, with `computation` as the CID of the code that ran, if given. `operated_by` defaults to the active signer's DID. With a notary signer, `operated_by` and `executed_on` default to the notary's."""
        ...

    @staticmethod
    def add_data_statement(
        data: List[_CID], *, _skip_proof: Optional[bool] = None, context: Optional[_Context] = None
    ) -> List[_CID]:
        """Registers a data statement for the CIDs in `data`."""
        ...

    @staticmethod
    def add_did_statement(
        did: str, *, _skip_proof: Optional[bool] = None, context: Optional[_Context] = None
    ) -> List[_CID]:
        """Registers a DID statement for `did`."""
        ...

    @staticmethod
    def add_entity_statement(
        entity: str, *, _skip_proof: Optional[bool] = None, context: Optional[_Context] = None
    ) -> List[_CID]:
        """Registers an entity statement for `entity`."""
        ...

    @staticmethod
    def add_governance_statement(
        subject: str,
        document: str,
        *,
        _skip_proof: Optional[bool] = None,
        context: Optional[_Context] = None,
    ) -> List[_CID]:
        """Registers a governance statement that links `subject` to `document`, the CID of a governance document such as a finalized `Declaration`."""
        ...

    @staticmethod
    def add_metadata_statement(
        subject: str,
        metadata: str,
        *,
        _skip_proof: Optional[bool] = None,
        context: Optional[_Context] = None,
    ) -> List[_CID]:
        """Registers a metadata statement that attaches `metadata`, a JSON string, to `subject`, and saves the JSON to the blob store. Fails if `metadata` is not valid JSON."""
        ...

    @staticmethod
    def add_vc_statement(
        subject: str, *, timestamp: Optional[str] = None, context: Optional[_Context] = None
    ) -> _CID:
        """Issues a verifiable credential for `subject` with the active signer, and registers it as a credential statement. Returns that statement's CID only, with no separate proof."""
        ...

    @staticmethod
    def add_storage_statement(
        data: str,
        stored_on: str,
        *,
        operated_by: Optional[str] = None,
        _skip_proof: Optional[bool] = None,
        context: Optional[_Context] = None,
    ) -> List[_CID]:
        """Adds a storage statement linking data to a storage location."""
        ...

    @staticmethod
    def register_statement(statement_json: str) -> None:
        """Register a statement from JSON string to the default context."""
        ...

    @staticmethod
    def add_model_signing_statement(
        collection_cid: str, model_signing_name: str, *, context: Optional[_Context] = None
    ) -> _CID:
        """Signs the model files in the collection `collection_cid` with the active signer, as an in-toto statement in a Sigstore bundle, and registers the bundle as a statement. `model_signing_name` names the model in the in-toto statement. Returns that statement's CID only, with no separate proof."""
        ...

# Stream module
class stream:
    @staticmethod
    def create(
        input_cids: List[_CID],
        operated_by: Optional[str] = None,
        executed_on: Optional[str] = None,
        timestamp: Optional[str] = None,
    ) -> Any:
        """creates a new computation stream"""
        ...

    @staticmethod
    def update(id: str, chunk: bytes) -> Any:
        """updates an existing computation stream with new data"""
        ...

    @staticmethod
    def finalize(
        id: str, static_output_cids: Optional[List[str]] = None, context: Optional[_Context] = None
    ) -> Any:
        """Finalizes the computation stream and creates the ComputationStatement and (optionally) the VC and VCStatement returns the CID of the computation statement"""
        ...
