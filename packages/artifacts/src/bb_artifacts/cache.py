"""Key of a result that is stored to be used again."""

from dataclasses import dataclass
from typing import Self

from bb_contracts import Digest, Reference, digest_of


@dataclass(frozen=True, slots=True)
class CacheKey:
    """Identifies everything that a cached result depends on.

    Attributes:
        digest: Digest of all parts of the key.
    """

    digest: Digest

    @classmethod
    def of(  # noqa: PLR0913
        cls,
        *,
        schema: Reference,
        data: Digest,
        access_scope: str,
        model: Digest | None,
        code: Digest,
        parameters: object,
    ) -> Self:
        """Build the key. Every part is required, so that none is forgotten silently.

        Args:
            schema: Form of the stored result.
            data: Digest of the input data.
            access_scope: Role or group of users that may read the result.
            model: Digest of the model, or `None` if the result needs no model.
            code: Digest of the code that creates the result.
            parameters: JSON value with all other settings, including the seed.

        Raises:
            ValueError: If the access scope is empty or the parameters are no JSON value.
        """
        if not access_scope.strip():
            raise ValueError("a cache key needs an access scope")
        return cls(
            digest_of(
                {
                    "schema": str(schema),
                    "data": str(data),
                    "access_scope": access_scope,
                    "model": None if model is None else str(model),
                    "code": str(code),
                    "parameters": parameters,
                }
            )
        )
