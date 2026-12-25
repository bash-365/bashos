void greet(const char *name);

int main(int argc, char **argv) {
  greet(argc > 1 ? argv[1] : "student");
  return 0;
}
