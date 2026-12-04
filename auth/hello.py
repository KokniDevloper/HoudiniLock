import asyncio
import secrets
from winrt.windows.security.credentials import (
    KeyCredentialManager, KeyCredentialCreationOption)
from winrt.windows.security.cryptography import CryptographicBuffer

async def _authenticate_helper() -> tuple[bool, str]:
    if not await KeyCredentialManager.is_supported_async():
        return False, "Windows Hello is required to use HoudiniLock."
    
    open_result = await KeyCredentialManager.open_async("HoudiniLock")
    if open_result.status == 0:
        credential = open_result.credential
    else:
        result = await KeyCredentialManager.request_create_async(
            "HoudiniLock", KeyCredentialCreationOption.FAIL_IF_EXISTS
        )
        if result.status != 0:
            return False, "Could not set up Windows Hello credential."
        credential = result.credential

    challenge = secrets.token_bytes(32)
    challenge_buffer = CryptographicBuffer.create_from_byte_array(challenge)
    sign_result = await credential.request_sign_async(challenge_buffer)
    if sign_result.status != 0:
        return False, "Windows Hello verification canceled or failed."
    return True, "Authenticated with Windows Hello."

def authenticate() -> tuple[bool, str]:
    return asyncio.run(_authenticate_helper())