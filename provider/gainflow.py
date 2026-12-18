from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError
from gainflow import GainflowApiError, GainflowClient


class GainflowProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        api_key = str(credentials.get("gainflow_api_key") or "").strip()
        if not api_key:
            raise ToolProviderCredentialValidationError("Enter your Gainflow API key.")
        try:
            # The balance call needs a valid key and spends no credits.
            with GainflowClient(api_key=api_key, timeout=20.0, max_retries=0) as client:
                client.account.balance()
        except GainflowApiError as error:
            if error.status in (401, 403):
                raise ToolProviderCredentialValidationError(
                    "Gainflow rejected this API key. Check it at https://app.gainflow.ai/api-keys."
                ) from error
            raise ToolProviderCredentialValidationError(
                f"Gainflow answered with an error ({error.status} {error.code})."
            ) from error
        except Exception as error:
            raise ToolProviderCredentialValidationError(
                "Could not reach the Gainflow API. Try again in a moment."
            ) from error
