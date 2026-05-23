
#include <cstddef>
#include <cstdint>
#include <intrin.h>
#include "Manifest\manifest.h"
#include <Windows.h>
#include "PELoader\PELoader.h"
#include "PELoader\PEImage.h"
#include "PELoader\TlsResolver.h"
#include "TlsCallbackProxy\TlsCallbackProxy.h"

PELoader::TlsResolver* _tlsResolver = nullptr;
PELoader::PEImage* _peImage = nullptr;
BOOL _entryPointCalled = FALSE;

extern "C" __declspec(dllexport) void _icall_2(std::uint32_t offset, std::uint64_t value)
{
  __addgsqword(offset, value);
}

void NTAPI TlsCallbackProxy(PVOID hModule, DWORD dwReason, PVOID pContext)
{
  if (_entryPointCalled == FALSE) return;

  if (dwReason == DLL_THREAD_DETACH)
  {
    _tlsResolver->ExecuteCallbacks(_peImage, dwReason, pContext);
    _tlsResolver->ClearTlsData();
  }
  else if (dwReason == DLL_THREAD_ATTACH)
  {
    _tlsResolver->InitializeTlsData(_peImage);
    _tlsResolver->ExecuteCallbacks(_peImage, dwReason, pContext);
  }
  else if (dwReason == DLL_PROCESS_ATTACH)
  {
    _tlsResolver->ExecuteCallbacks(_peImage, dwReason, pContext);
  }
  else if (dwReason == DLL_PROCESS_DETACH)
  {
    _tlsResolver->ExecuteCallbacks(_peImage, dwReason, pContext);
  }
}

extern "C" __declspec(dllexport) std::uint8_t _icall_1(const std::uint8_t* data, int size, std::uintptr_t context)
{
  (void)size;

  auto peLoader = new PELoader::PELoader();
  _tlsResolver = new PELoader::TlsResolver();

  LPVOID imageBase = peLoader->LoadPE(_tlsResolver, (LPVOID)data);
  _peImage = new PELoader::PEImage(imageBase);

  delete peLoader;

  auto entryPoint = reinterpret_cast<LPTHREAD_START_ROUTINE>(_peImage->GetEntryPoint());
  _entryPointCalled = TRUE;
  entryPoint(reinterpret_cast<void*>(context));

  return 1;
}
