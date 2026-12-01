import asyncio
from winrt.windows.security.credentials import (
    KeyCredentialManager, KeyCredentialCreationOption)

async def main():
    if not await KeyCredentialManager.is_supported_async():
        print("Hello Necessary to use Houdini")
        return
    result = await KeyCredentialManager.request_create_async(
        "HoudiniLock", KeyCredentialCreationOption.REPLACE_EXISTING)
    print(result.status)
    

asyncio.run(main())