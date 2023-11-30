
#include "skia-simplify.cpp"

//void SkDebugf(const char format[], ...) { }

int main() {
    SkPath path;
    Simplify(path, &path);
    return 0;
}
