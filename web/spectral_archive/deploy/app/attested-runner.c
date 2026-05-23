// gcc -Wall -Wextra -Werror -o attested-runner attested-runner.c -lcrypto

#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <openssl/evp.h>
#include <openssl/pem.h>

extern const char *PUBLIC_KEY_PEM;

static int read_file(const char *path, unsigned char **data, size_t *len)
{
  FILE *f;
  long sz;
  unsigned char *buf;

  f = fopen(path, "rb");
  if (!f)
  {
    perror("fopen");
    return 0;
  }

  if (fseek(f, 0, SEEK_END) != 0)
  {
    perror("fseek");
    fclose(f);
    return 0;
  }

  sz = ftell(f);
  if (sz <= 0)
  {
    fprintf(stderr, "invalid file length: %s\n", path);
    fclose(f);
    return 0;
  }

  rewind(f);
  buf = malloc((size_t)sz);
  if (!buf)
  {
    fprintf(stderr, "malloc failed\n");
    fclose(f);
    return 0;
  }

  if (fread(buf, 1, (size_t)sz, f) != (size_t)sz)
  {
    perror("fread");
    fclose(f);
    free(buf);
    return 0;
  }

  if (fclose(f) != 0)
  {
    perror("fclose");
    free(buf);
    return 0;
  }

  *data = buf;
  *len = (size_t)sz;
  return 1;
}

static EVP_PKEY *load_public_key(void)
{
  BIO *bio = BIO_new_mem_buf(PUBLIC_KEY_PEM, -1);
  EVP_PKEY *pkey;

  if (!bio)
  {
    fprintf(stderr, "BIO_new_mem_buf failed\n");
    return NULL;
  }

  pkey = PEM_read_bio_PUBKEY(bio, NULL, NULL, NULL);
  BIO_free(bio);

  if (!pkey)
  {
    fprintf(stderr, "PEM_read_bio_PUBKEY failed\n");
    return NULL;
  }

  return pkey;
}

static int verify_signature(EVP_PKEY *pkey,
                            unsigned char *data,
                            size_t data_len,
                            unsigned char *sig,
                            size_t sig_len)
{
  EVP_MD_CTX *ctx = EVP_MD_CTX_new();
  int ok = 0;

  if (!ctx)
  {
    fprintf(stderr, "EVP_MD_CTX_new failed\n");
    return 0;
  }

  if (EVP_DigestVerifyInit(ctx, NULL, EVP_sha256(), NULL, pkey) != 1)
  {
    EVP_MD_CTX_free(ctx);
    return 0;
  }

  if (EVP_DigestVerifyUpdate(ctx, data, data_len) != 1)
  {
    EVP_MD_CTX_free(ctx);
    return 0;
  }

  if (EVP_DigestVerifyFinal(ctx, sig, sig_len) == 1)
  {
    ok = 1;
  }

  EVP_MD_CTX_free(ctx);
  return ok;
}

int main(int argc, char **argv)
{
  unsigned char *file_data = NULL;
  unsigned char *sig_data = NULL;
  size_t file_len = 0;
  size_t sig_len = 0;
  EVP_PKEY *pkey;
  int verified;
  char *newargv[2];

  if (argc != 3)
  {
    fprintf(stderr, "usage: %s <script> <signature>\n", argv[0]);
    return 1;
  }

  if (!read_file(argv[1], &file_data, &file_len))
  {
    fprintf(stderr, "failed to read script\n");
    return 1;
  }

  if (!read_file(argv[2], &sig_data, &sig_len))
  {
    fprintf(stderr, "failed to read signature\n");
    free(file_data);
    return 1;
  }

  pkey = load_public_key();
  if (!pkey)
  {
    free(file_data);
    free(sig_data);
    return 1;
  }

  verified = verify_signature(pkey, file_data, file_len, sig_data, sig_len);

  EVP_PKEY_free(pkey);
  free(file_data);
  free(sig_data);

  if (!verified)
  {
    fprintf(stderr, "verification failed\n");
    return 1;
  }

  newargv[0] = argv[1];
  newargv[1] = NULL;

  uid_t euid = geteuid();
  if (setresuid(euid, euid, euid) < 0)
  {
    perror("setresuid");
    return 1;
  }

  usleep(500000);

  char *clean_envp[] = { NULL };
  execve(argv[1], newargv, clean_envp);

  perror("execve");
  return 1;
}
