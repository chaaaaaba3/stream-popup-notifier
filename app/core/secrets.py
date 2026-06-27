from __future__ import annotations

import keyring
from keyring.errors import KeyringError


class SecretStore:
    def __init__(self, service_name: str) -> None:
        self.service_name = service_name

    def get(self, key_name: str) -> str | None:
        try:
            return keyring.get_password(self.service_name, key_name)
        except KeyringError:
            return None

    def set(self, key_name: str, value: str) -> None:
        keyring.set_password(self.service_name, key_name, value)

    def delete(self, key_name: str) -> None:
        try:
            keyring.delete_password(self.service_name, key_name)
        except KeyringError:
            return
