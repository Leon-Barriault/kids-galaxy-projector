"""Enrollment failures that the API maps to calm, non-technical messages."""

from app.domain.errors import DomainError, NotFoundError, RateLimitedError, ValidationError


class EnrollmentError(DomainError):
    default_message_key = "enroll_failed"


class EnrollmentValidationError(ValidationError):
    default_message_key = "enroll_failed"


class TokenExpiredError(EnrollmentError):
    default_message_key = "qr_expired_title"


class TokenUsedError(EnrollmentError):
    default_message_key = "qr_used_title"


class TokenUnknownError(EnrollmentError):
    default_message_key = "qr_unknown_title"


class EnrollmentRateLimitedError(RateLimitedError):
    default_message_key = "too_many_attempts"


class LastManagerError(EnrollmentError):
    default_message_key = "tablet_last_manager"


class TabletNotFoundError(NotFoundError):
    default_message_key = "tablet_not_found"


class SetupLockedError(EnrollmentError):
    default_message_key = "setup_locked"


class ManagerAlreadyLinkedError(EnrollmentError):
    default_message_key = "setup_manager_exists_title"


class EnrollmentCertificatesUnavailableError(EnrollmentError):
    default_message_key = "enrollment_certs_unavailable"
    error_code = "enrollment_certs_unavailable"


class EnrollmentSignerUnavailableError(EnrollmentCertificatesUnavailableError):
    """The certificates are fine, but the program that signs with them is not running."""

    default_message_key = "enrollment_signer_unavailable"


class RoomCertificateExpiredError(EnrollmentError):
    default_message_key = "room_certificate_expired"
    error_code = "room_certificate_expired"
