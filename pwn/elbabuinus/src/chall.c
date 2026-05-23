// lcc -o chall -fPIE chall.c -Wl,-z,relro,z,now

#include <stdio.h>
#include <stdbool.h>

#define BUFSZ 0x20

void vuln(void)
{
  char buf[BUFSZ] = "";

  while (true)
  {
    fgets(buf, sizeof(buf), stdin);
    printf(buf);
  }
}

__attribute__((constructor)) void init()
{
  setvbuf(stdin , NULL, _IONBF, 0);
  setvbuf(stdout, NULL, _IONBF, 0);
  setvbuf(stderr, NULL, _IONBF, 0);
}

void main(void)
{
  vuln();
}
