import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from eqty_sdk._rust import CID, get_cid_for_json, signer

logger = logging.getLogger("eqty.sdk.declaration")


@dataclass
class Declaration:
    """A governance document: a statement, with the CIDs of its controls and attachments.

    Build it, call `finalize()`, then link it to an asset with `add_declaration()`, which
    records a governance statement.

    Args:
        subject_line: A one-line summary of the declaration.
        statement: The text of the declaration.

    """

    subject_line: str
    """A one-line summary of the declaration."""
    statement: str
    """The text of the declaration."""

    submitted_at: Optional[str] = field(default=None, init=False)
    """When `finalize()` was called, as an RFC 3339 UTC timestamp; `None` before then."""
    submitted_by: Optional[str] = field(default=None, init=False)
    """The DID key of the signer that was active at `finalize()`; `None` before then."""
    control_cid: List[str] = field(default_factory=list, init=False)
    """The CIDs of the controls the declaration concerns."""
    attachment_cid: List[str] = field(default_factory=list, init=False)
    """The CIDs of the declaration's attachments."""
    extra: Dict[str, str] = field(default_factory=dict, init=False)
    """Any other fields, by name."""
    _cid: Optional[CID] = field(default=None, init=False, repr=False)

    @staticmethod
    def new(subject_line: str, statement: str) -> "Declaration":
        """The same as the constructor."""
        declaration = Declaration(subject_line, statement)
        return declaration

    def add_attachment_cid(self, cid: str) -> "Declaration":
        """Appends the CID to the attachment cid list of the declaration."""
        self.attachment_cid.append(cid)
        return self

    def add_control_cid(self, cid: str) -> "Declaration":
        """Appends the CID to the control cid list of the declaration."""
        self.control_cid.append(cid)
        return self

    def add_extra(self, key: str, val: str) -> "Declaration":
        """Adds or Overwrites the key/value in the extra field of the declaration."""
        self.extra[key] = val
        return self

    def finalize(self) -> "Declaration":
        """Stamps the declaration with the time and the signer, and computes its CID.

        The signer is the active signer's DID key. The declaration's JSON is saved to the blob
        store. Call it after the last change.
        """
        self.submitted_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.submitted_by = signer.get_active_signer_did_key()

        declaration_json = self.to_json()
        logger.debug(f"Finalizing declaration. {declaration_json}")
        self._cid = get_cid_for_json(declaration_json, True)
        logger.info(f"Declaration CID: {self._cid}")
        return self

    def cid(self) -> CID:
        """The CID that `finalize()` computed. Raises `RuntimeError` before `finalize()`."""
        if self._cid is not None:
            return self._cid
        raise RuntimeError("you must call .finalize() before you can access the declarations cid.")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary, omitting empty/None values."""
        result: Dict[str, Any] = {}

        result["submittedAt"] = self.submitted_at
        result["submittedBy"] = self.submitted_by
        result["controlCid"] = self.control_cid

        # Add optional fields only if they have values
        if self.subject_line:
            result["subjectLine"] = self.subject_line
        if self.statement:
            result["statement"] = self.statement
        if self.attachment_cid:
            result["attachmentCid"] = self.attachment_cid
        if self.extra:
            result["extra"] = self.extra

        return result

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict())
