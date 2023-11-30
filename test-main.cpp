
#include <include/core/SkPath.h>
#include <include/utils/SkParsePath.h>
#include <include/pathops/SkPathOps.h>

//void SkDebugf(const char format[], ...) { }

int main() {
    SkPath path0, path1;
    SkParsePath::FromSVGString("M 0 0 L 1 2 L 2 0 Z", &path0);
    Simplify(path0, &path1);
    Op(path0, path1, kUnion_SkPathOp, &path0);
    return 0;
}
