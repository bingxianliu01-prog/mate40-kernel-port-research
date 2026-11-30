/* A standalone compiler ABI probe. This is not part of the kernel. */
extern void consume_buffer(char *buffer);

void guard_probe(void)
{
    char buffer[32];

    consume_buffer(buffer);
}
