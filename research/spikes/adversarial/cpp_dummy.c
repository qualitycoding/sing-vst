/* Valid ELF shared library that deliberately does NOT export OrtGetApiBase. */
int singvst_dummy_symbol(void) { return 42; }
