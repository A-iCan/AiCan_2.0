"""
MergeProof SDK Exceptions.
"""


class MergeProofException(Exception):
    """Base exception for MergeProof SDK."""
    pass


class AuthenticationError(MergeProofException):
    """Raised when authentication fails."""
    pass


class APIError(MergeProofException):
    """Raised when API call fails."""
    pass


class ValidationError(MergeProofException):
    """Raised when input validation fails."""
    pass
