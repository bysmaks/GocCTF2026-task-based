# Mystery Lock | Hard | reverse

## Информация

> Как у тебя с математикой, ревёрсер?

## Деплой
не требуется

## Per-instance deploy

Нет

## Выдать участникам

[MysteryLock.zip](public/MysteryLock.zip)

## Описание

Реверс UWP-шного калькулятора Windows 11

## Решение

Распаковываем файлы и видим два файла - README.txt и MysteryLock.exe. README говорит нам установить винду 11 и поставить калькулятор из MS Store последней версии. MysteryLock, соответственно, является главной частью таска. Откроем в [Detect-It-Easy](https://github.com/horsicq/Detect-It-Easy):

![Detect-It-Easy output](solve/images/image.png)

Таск покрыт Enigma Virtual Box, благо инструменты для распаковки [есть](https://github.com/mos9527/evbunpack). Используем его чтобы распаковать настоящий пейлод, получаем следующее:

![evbunpack result](solve/images/image-1.png)

Итого у нас два файла - .exe и .dll. Давайте запустим .exe и посмотрим, что произойдёт - откроётся калькулятор. Наверное потому автор просил нас его обновить. Окей, но пока непонятно что происходит после открытия калькулятора, начнём с мониторинга интересных вызовов винапи через [API Monitor](http://www.rohitab.com/apimonitor) (запускать будем оригинальный .exe ибо распакованный не запустит калькулятор). Я включил фильтры только на Process & Threads так как посчитал что наиболее интересным будет увидеть как оно запускает калькулятор и что может делать после этого, и после этого выключил функции TlsGetValue/TlsSetValue и GetCurrentThreadId + GetCurrentProcess, так как они мусорили в логи, после этого получаем вот такую картину:

![API Monitor output](solve/images/image-2.png)

Если помониторить после этого все вызовы и посмотреть где встречается указатель который оно использует как lpStartAddress то можно увидеть в логах что сверху получается адрес LoadLibraryW из kernel32.dll. Сам процесс по PID из верхнего OpenProcess можно распознать как процесс айди калькулятора. То есть в калькулятор грузится какая-то либка. Давайте прицепимся к калькулятору через x64dbg и посмотрим какие длл-ки там есть при обычном запуске и после.

Сначала попытавшись это сделать получим краш процесса при попытке прицепится к процессу который запустил MysteryLock.exe. Связано это с self-crc32 проверками внутри бинаря, для обхода отключим все дефолтные бряки внутри x64dbg, и прицепимся, а в дальнейшем для безопасности будем ставить только хардварные бряки. Итак, после всего этого обнаружим интересный модуль внутри калькулятора, которого до этого там точно не было:

![mysterylock.dll loaded](solve/images/image-3.png)

То есть .exe является лишь инжектором mysterylock.dll которую мы вытащили из Enigma VB. Давайте глянем что внутри этой длл-ки есть, и обнаружим сразу 5 экспортов наружу:

![exports](solve/images/image-4.png)

_icall_0/1/2 являются наиболее интересными. Начнём по порядку, с _icall_0:

![icall_0](solve/images/image-5.png)

1 функция если глянуть внутрь является какой-то nativeaot стабкой, последняя - просто пастит наш поинтер в другое место. А вот та что по центру интереснее, внутри она вызывает две функции, первая делает непонятно что, а вот на вторую мы глянем:
```cpp
 someTable = *(_QWORD *)(g_SomeTable + 8);
  listLen = *(_DWORD *)(someTable + 8);
  if ( listLen <= 0 )
  {
LABEL_14:
    sub_180003CD0();
    return 2;
  }
  else
  {
    currentEntry = (__int64 *)(someTable + 16);
    while ( 1 )
    {
      v3 = *currentEntry;
      v4 = currentEntry[1];
      v5 = *((_DWORD *)currentEntry + 5);
      v6 = sub_180003B40(*((unsigned int *)currentEntry + 4));
      v7 = v6;
      if ( v6 )
      {
        v8 = (unsigned int)sub_180004E10(v6);
        if ( v3 )
        {
          v9 = v3 + 16;
          v10 = *(_DWORD *)(v3 + 8);
        }
        else
        {
          v9 = 0;
          v10 = 0;
        }
        if ( v4 )
        {
          v11 = v4 + 16;
          v12 = *(_DWORD *)(v4 + 8);
        }
        else
        {
          v11 = 0;
          v12 = 0;
        }
        v18[2] = v9;
        LODWORD(v18[3]) = v10;
        v18[0] = v11;
        LODWORD(v18[1]) = v12;
        v13 = sub_180004C20(v7, v8, &v18[2], v18);
        if ( v13 )
          break;
      }
      currentEntry += 3;
      if ( !--listLen )
        goto LABEL_14;
    }
```
Если посмотреть в sub_180004E10 то в ней можно увидеть такой кусок кода:
```cpp
 if ( (unsigned int)sub_180004830(v8, v6) )
  {
    while ( (unsigned int)sub_1800038C0(*(_QWORD *)v6) != a1 )
    {
      if ( !(unsigned int)sub_1800049C0(v8, v6) )
      {
        v4 = 0;
        goto LABEL_9;
      }
    }
    v4 = *(_QWORD *)&v6[16];
  }
```
1 и 3 функция внутри содержат референсы на вот эти константы:

![consts](solve/images/image-6.png)

В то время как по центру выглядит так:
```cpp
__int64 __fastcall sub_1800038C0(__int64 a1)
{
  __int64 result; // rax
  int v2; // edx
  unsigned __int16 *v3; // rcx
  unsigned __int16 v4; // r8

  result = 2166136261LL;
  v2 = *(_DWORD *)(a1 + 8);
  if ( v2 > 0 )
  {
    v3 = (unsigned __int16 *)(a1 + 12);
    do
    {
      v4 = *v3;
      if ( (unsigned int)*v3 - 65 <= 0x19 )
        v4 += 32;
      result = 16777619 * (v4 ^ (unsigned int)result);
      ++v3;
      --v2;
    }
    while ( v2 );
  }
  return result;
}
```

По итогу собирая вместе: sub_180004E10 - ищет модуль по FNV-хэшу. Переименовали, идём обратно во внутрянку _icall_0:
```cpp
     neededModule = FindModuleByHash(*((unsigned int *)currentEntry + 4));
      v7 = neededModule;
      if ( neededModule )
      {
        v8 = (unsigned int)sub_180004E10(neededModule);
```
Заглянем внутрь sub_180004E10:
```cpp
__int64 __fastcall sub_180004E10(__int64 moduleBase)
{
  int v2; // eax
  _QWORD *v4; // rbx

  if ( !moduleBase )
  {
    v4 = sub_1801175E0((__int64)&unk_18027E5F0);
    if ( *(&qword_1802797E0 - 1) )
      sub_180111558();
    sub_180008940(*(_DWORD *)(*(_QWORD *)(qword_18024A668 + 8) + 164LL) ^ 0x5C19CAB2u);
    sub_18001AF00((__int64)v4);
    sub_180117B60((__int64)v4);
  }
  v2 = addPtr(moduleBase, 0x3C);
  return addPtr(moduleBase, (unsigned int)(v2 + 0x50));
}
```
if (!moduleBase) - просто хандл ошибки, скипаем.

addPtr - просто функа что складывает два аргумента и читает как поинтер на инт. Итого данная штука принимает базовый адрес модуля и делает:
```cpp
        int peHeaderOffset = *(int*)(moduleBase + 0x3C);
        return *(int*)(moduleBase + peHeaderOffset + 0x50);
```
+0x3c это поле где хранится оффсет до PE хедера, +0x50 это SizeOfImage.
Итого данная функция возвращает SizeOfImage модуля.

После этого идёт вызов:
```cpp
v13 = sub_180004C20(moduleHnadle, sizeOfImage, &someTableData[2], someTableData);
```
И внутри в целом можно легко распознать скан паттерна по байтам:
```cpp
while (...) {
    while (...) {
      if ( *(_BYTE *)(v4 + v9) )
      {
        v10 = (unsigned int)(v8 + v9);
        if ( (unsigned int)v10 >= a2 )
          goto LABEL_15;
        if ( *(_BYTE *)(a1 + v10) != *(_BYTE *)(v6 + v9) )
          break;
      }
    }
}
```
Окей то есть подводя итоги первый цикл просто ищет какой-то паттерн внутри какого-то модуля. Давайте вытаскивать в динамике что там происходит, во-первых заинжектим длл вручную (DllMain у неё ничего не делает - значит один из экспортов является энтрипоинтом), во-вторых вызовем _icall_0 с хардварным бряком внутри из x64dbg. Начнём с инжекта:
1. Надо использовать [эту штуку](https://github.com/StackOverflowExcept1on/uwp-injector), т.к. калькулятор UWP и требует AnyPackage ACL настройки и прочих вещей  
2. Вызвать _icall_0 через x64dbg можно так: `createthread injected_MysteryLock.dll:_icall_0, 0`

Поставим бряк на 0x39FC, и увидим в rbx поинтер на один из айтемов таблицы:

![table entry dump](solve/images/image-7.png)

Отсюда по оффсетам видим:
- +16 = mod fnv-hash = 0xA946F118
- +0x20+16 = pattern = 0x40, 0x53, 0x48, 0x83, 0xEC, ... [0x40 байт]
- +0x78+16 = wildcard =  0xFF, 0xFF, 0xFF, 0xFF, ... [0x40 байт]

При этом в рантайме видим что 0xA946F118 резолвится в `CalcViewModel.dll`. Итак, теперь у нас есть модуль и функция в ней, продолжим анализ в статике:
```cpp
      funcPattern = findFuncPattern(moduleHnadle, sizeOfImage, &someTableData[2], someTableData);
        if ( funcPattern )
          break;
      }
      currentEntry += 3;
      if ( !--listLen )
        goto LABEL_14;
    }
    probFunc = funcPattern + somePatternOffsetMb;
    sub_1801192B0(&someTableData[4]);
    v16 = sub_180113A64();
    sub_180119300(&someTableData[4]);
    if ( v16 <= 1 )
    {
      if ( (unsigned int)sub_180004600(probFunc, sub_180003C20, v19) )
```

Последний вызов очень напоминает что-то типа хука - передаётся оригинальный указатель и новая функция. Давайте пойдём в эту функу и поставим бряк на ней, а затем попробуем потыкать что-нибудь в калькуляторе, и вуаля:

![bp trigger](solve/images/image-8.png)

Причём заметим значение в RDX (аргумент после this*) = 0x8a = 138. Я получил это нажав в калькуляторе на 8. Если мы забьём данную константу в коде калькулятора [на гитхабе](https://github.com/search?q=repo%3Amicrosoft%2Fcalculator%20138&type=code) то первым же результатом увидим:

![command found](solve/images/image-9.png)

Итого получаем что программа слушает нажатия на клавиши внутри хука который стоит на оффсете +0x3C20. Если мы найдём эту функу по паттерну и попытаемся соотнести с тем что по коду принимает команды то получим (по switch/case можно увидеть какие команды оно сравнивает и поискать функу по сурсам которая принимает команду и делает такие же проверки), что это `CalculatorManager::SendCommand`. Теперь идём тыкаться в хук:

```cpp
__int64 __fastcall sub_180003C20(__int64 thisPtr, unsigned int commandId)
{
  void (__fastcall *probOriginalFunc)(__int64, _QWORD); // rdi
  __int64 v6; // [rsp+0h] [rbp-A8h] BYREF
  __int64 v7; // [rsp+24h] [rbp-84h]
  unsigned int v8; // [rsp+2Ch] [rbp-7Ch]
  _QWORD v9[2]; // [rsp+30h] [rbp-78h] BYREF
  _BYTE v10[96]; // [rsp+40h] [rbp-68h] BYREF

  v9[0] = 0;
  v9[1] = 0;
  some_internal_tls_stuff_1(&v6 + 6);
  probOriginalFunc = (void (__fastcall *)(__int64, _QWORD))qword_18024BE50;
  v7 = thisPtr;
  v8 = commandId;
  some_internal_tls_stuff((__int64)v10);
  probOriginalFunc(v7, v8);
  idk_error((__int64)v10);
  sub_180002850(thisPtr, commandId);
  return copy_ptr_result(v9);
}
```
Здесь единственная интересная функция - sub_180002850. Так как она единственная которая хоть как-то реагирует на айди нажатой кнопки, пойдём внутрь:
```cpp
__int64 __fastcall HandlePress(__int64 thisPtr, unsigned int commandId)
{
  firstField = 0;
  secondField = 0;
  if ( unk_1802797A0[-1] )
    sub_1801114B8();
  v8 = *(_QWORD *)(qword_18024A638 + 8);
  sub_18003EE70();
  v11 = 1;
  hashedCmdId = SomeCustomHash(commandId);
  if ( hashedCmdId == 0x8AD2 )
  {
    sub_180002B10(thisPtr);
    ClearStuff();
  }
  else
  {
    firstField = &unk_18025B4D0;
    v5 = GetSomeOffset(thisPtr);
    if ( (unsigned int)GetSomeOtherOffset(v5, 64, &firstField)
      && (v6 = GetSomeOffset(thisPtr), (unsigned int)GetSomeOtherOffset(v6, 216, &secondField)) )
    {
      sub_180002960(hashedCmdId, firstField, secondField);
    }
    else
    {
      ClearStuff();
    }
  }
  return sub_18003F000(v8);
}
```
Причём в функции sub_180002960 видим что-то типа:
```cpp
 sub_1800168D0(*(_QWORD *)(qword_18024A638 + 16), 1, *(_QWORD *)(qword_18024A638 + 16), 0, *(_DWORD *)(v5 + 8) - 1);
  sub_1800168D0(v4[3], 1, v4[3], 0, *(_DWORD *)(v4[3] + 8LL) - 1);
  sub_1800168D0(v4[4], 1, v4[4], 0, *(_DWORD *)(v4[4] + 8LL) - 1);
  v9 = v4[2];
  if ( !*(_DWORD *)(v9 + 8) )
    goto LABEL_14;
  *(_WORD *)(v9 + 2LL * (unsigned int)(*(_DWORD *)(v9 + 8) - 1) + 16) = a1;
  v10 = v4[3];
  if ( !*(_DWORD *)(v10 + 8) )
    goto LABEL_14;
  sub_1801177F0(v10 + 8LL * (unsigned int)(*(_DWORD *)(v10 + 8) - 1) + 16);
  v11 = v4[4];
  if ( !*(_DWORD *)(v11 + 8) )
    goto LABEL_14;
  sub_1801177F0(v11 + 8LL * (unsigned int)(*(_DWORD *)(v11 + 8) - 1) + 16);
  result = *(unsigned int *)(v9 + 8);
  LODWORD(unk_1802797A0[0]) = *(_DWORD *)(v9 + 8);
```
То есть оно берёт и добавляет 3 значения в что-то типа массивов. Если глянуть в дебаге то можно увидеть что добавляет туда оно именно наши аргументы - hashedCmdId, firstField, secondField. И сами поля можно в дебаге рассмотреть и плюс-минус прикинуть с чем их едят, - RCX = hashedCommandId. RDX даёт нам указатель в интересное место которое выглядит как строка:

![utf-16 string](solve/images/image-10.png)

Это просто UTF-16 строка: "88" (я нажал два раза 8 в калькуляторе) - то есть это наш реальный дисплей внутри приложения.
Окей, то есть один из буфферов собирает строку дисплея (DisplayValue). Другой - захэшированные айди команд. Осталось разгадать ещё один, он хранится в R8:

![R8 data](solve/images/image-11.png)

Здесь находится ещё одна UTF-16 строка:
```py
>>> bytes.fromhex(...).decode('utf16', errors='ignore')
'Отображать как 88\x00'
```
Как мы видим - это локализиованная строка предназначенная для экранного диктора (AutomationName). Окей, теперь у нас есть все три буффера. Осталось понять что триггерит этот кусок кода и что он делает:
```cpp
 if ( v4 == 0x8AD2 )
  {
    sub_180002B10(thisPtr);
    ClearStuff();
  }
```
0x8AD2 мы можем забрутфорсить по всем существующим CommandId и прийти к тому что это хэш знака равно. Значит при клике на равно запускается какой-то интересный пейлод. Так как здесь очень много реверса в лоб, то оставляю эту часть как задание для читателя, но в общем интересный пейлод выглядит так:
```cpp
 if ( *(_DWORD *)(*(_QWORD *)(qword_18024A638 + 16) + 8LL) != v3 || !(unsigned int)BuildKey((char *)v16 + 8) )
      goto LABEL_24;
  ...
 v4 = *(_QWORD *)(globalPayloadPtr + 8);
 if ( v4 )
 {
   v5 = v4 + 16;
   v6 = *(_DWORD *)(v4 + 8);
 }
 else
 {
   v5 = 0;
   v6 = 0;
 }
 if ( *((_QWORD *)&v16[0] + 1) )
 {
   v7 = *((_QWORD *)&v16[0] + 1) + 16LL;
   keyHandle = *(_DWORD *)(*((_QWORD *)&v16[0] + 1) + 8LL);
 }
 else
 {
   v7 = 0;
   keyHandle = 0;
 }
 *(_QWORD *)&payloadBlob = v5;
 DWORD2(payloadBlob) = v6;
 *(_QWORD *)&keyHandle_1 = v7;
 DWORD2(keyHandle_1) = keyHandle;
 v9 = Decrypt(&payloadBlob, &keyHandle_1);
 ...
   if ( !(unsigned int)extract_payload(&payloadBlob, v16)
      || (!*(_QWORD *)&v16[0]
        ? (v12 = 0, v13 = 0)
        : (v12 = *(_QWORD *)&v16[0] + 16LL, v13 = *(_DWORD *)(*(_QWORD *)&v16[0] + 8LL)),
          *(_QWORD *)&payloadBlob = v12,
          DWORD2(payloadBlob) = v13,
          result = call_icall_1(&payloadBlob, a1),
          !(_DWORD)result) )
```
При этом если в дебаге посмотреть buildkey то можно увидеть что ключ составляется как:
```py
K0 = b''.join(le16(x) for x in TransformedCommandIdsArray)

display_transcript = '\n'.join(DisplayValuesArray).encode('utf-8')
automation_transcript = '\n'.join(AutomationStringArray).encode('utf-8')

K1 = SHA512(
    display_transcript +
    SHA256(automation_transcript)
)

FullKey = K0 + K1
```
Алгоритм дешифрования является кастомным и выглядит как:
```py
def decrypt(blob: bytes, key_material: bytes) -> bytes:
    command_key = key_material[:COMMAND_KEY_SIZE]
    key_count = COMMAND_KEY_SIZE // BLOCK_SIZE
    output = bytearray(len(blob))

    for offset in range(0, len(blob), BLOCK_SIZE):
        block = blob[offset:offset + BLOCK_SIZE]
        cipher_block = bytearray(block)

        if offset >= MASK_START_OFFSET:
            mask = hashlib.sha512(key_material + offset.to_bytes(8, 'little')).digest()
            for index in range(len(cipher_block)):
                cipher_block[index] ^= mask[index]

        key_offset = ((offset // BLOCK_SIZE) % key_count) * BLOCK_SIZE
        key_value = int.from_bytes(command_key[key_offset:key_offset + BLOCK_SIZE], 'little')
        cipher_value = int.from_bytes(cipher_block.ljust(BLOCK_SIZE, b'\x00'), 'little')
        plain_value = (cipher_value - key_value) & ((1 << 128) - 1)
        plain_block = plain_value.to_bytes(BLOCK_SIZE, 'little')
        output[offset:offset + len(block)] = plain_block[:len(block)]

    return bytes(output)
```

То есть по сути минималистичный блочный шифр, причём по структуре видно что можно атаковать используя KPA (запомните это). Далее extract_payload просто бьёт блоб на несколько частей - SHA256 и данные, и сверяет данные с SHA256 чексуммой. Следующая функция вызывает _icall_1. Давайте глянем как она выглядит:

```cpp
char __fastcall icall_1(__int64 a1, __int64 a2, __int64 a3)
{
  v5 = (void *)sub_180174D60(1u);
  v6 = (_DWORD *)sub_180174D60(4u);
  ModuleHandleW = GetModuleHandleW(0);
  v9 = *((int *)ModuleHandleW + 15);
  if ( *(_DWORD *)((char *)ModuleHandleW + v9 + 212)
    && (v9 = *(unsigned int *)((char *)ModuleHandleW + v9 + 208), (_DWORD)v9)
    && (v9 += (__int64)ModuleHandleW) != 0
    && (v10 = *(int **)(v9 + 16)) != 0 )
  {
    v11 = *v10;
  }
  else
  {
    v11 = 0;
  }
  *v6 = v11;
  qword_18025A4E0 = (__int64)v6;
  v12 = sub_180112B00(v9, v8, a1);
  v13 = (__int64 *)sub_180174D60(0x28u);
  qword_18025A4D8 = (__int64)v13;
  v13[3] = v12;
  *v13 = v12;
  v14 = v12 + *(int *)(v12 + 60);
  v13[1] = v14;
  v13[2] = *(unsigned __int16 *)(v14 + 20) + v14 + 24;
  v13[4] = v12 + *(unsigned int *)(v14 + 40);
  j_j_free(v5);
  dword_18025A4D0 = 1;
  (*(void (__fastcall **)(__int64))(qword_18025A4D8 + 32))(a3);
  return 1;
}
```

И если начать заглядывать во внутренние функции то можно увидеть парсинг PE, загрузку библиотек, и танцы с бубном над Teb/TLS текущего бинаря:
```cpp
 v39 = *((unsigned int *)v28 + 0x3C);
  if ( (_DWORD)v39 && *(_DWORD *)&v7[v39 + 4] )
  {
    v40 = &v7[v39 + 20];
    do
    {
      v41 = LoadLibraryA(&v7[*((unsigned int *)v40 - 4)]);
```
Целую кучу оффсетов указывают нам на то что данная функция парсит PE-файл, но то что она парсит - это то, что передали в _icall_1 => наш дешифрованный инпут. Вспоминаем про KPA и DOS-stub и теперь мы можем найти первые несколько байт плейнтекста + оригинальный инпут в калькулятор. Если мы знаем инпут - можем посчитать как будет выглядеть DisplayValue и AutomationName. Единственное что нам непонятно - какая локаль использовалась автором для шифрования, так что переберём все варианты из [ресурсов калькулятора](https://github.com/microsoft/calculator/tree/080a3c7955e50e069be98769bab247d34386f237/src/Calculator/Resources) + не забываем про форматирование чисел, что тоже меняется от региона. Получаем [скрипт](./solve/extract_binary.py) для того, чтобы вытащить блоб из памяти. И узнаём, что данное чудо было получено используя вьетнамский калькулятор.

После его запуска получаем вторую стадию. Там по константам легко вытягиваем что это MISTY1, и по xref-ам для encrypt функции вытаскиваем блобы шифротекста, ключа и IV. И пишем скрипт для дешифровки. Для получения плашечки Correct в калькуляторе надо поставить флаг в MYSTERY_LOCK_FLAG и нажать следующую последовательность во вьетнамской версии калькулятора:
```
%  +  5  0  5  .  ×  -  √  %  x²  CE  6  √  %  +  =
```

![Final solve](solve/images/image-12.png)

[Финальный сплойт](./solve/solve.py)

## Флаг

`goctf{my_n4t1v3a07_4pp_l1v3s_1n_y0ur_c4lcul470r_r3nt_fr33_btw}`
