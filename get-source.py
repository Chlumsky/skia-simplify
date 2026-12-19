
import sys
import os
import re
import shutil

if len(sys.argv) < 2:
    print('Usage: python get-source.py <skia-directory> <target-directory>')
    sys.exit()

srcDir = sys.argv[1]
dstDir = sys.argv[2] if len(sys.argv) > 2 else '.'
withSvgParser = True

# Build dependency tree
reInclude = re.compile(r'#\s*include\s+[<"]([^>"]+)[>"]')
fileDeps = { }

def parseIncludes(sourceCode):
    includes = [ ]
    matches = reInclude.findall(sourceCode)
    for match in matches:
        includes.append(match)
    return includes

def mapSourceDirectory(dirName):
    dirPath = os.path.join(srcDir, dirName)
    for root, dirs, files in os.walk(dirPath):
        for fileName in files:
            if fileName.lower().endswith(('.h', '.hpp', '.c', '.cpp')):
                filePath = os.path.join(root, fileName)
                relPath = os.path.join(os.path.relpath(root, srcDir), fileName).replace('\\', '/')
                with open(filePath, 'r', encoding='utf-8') as f:
                    fileDeps[relPath] = parseIncludes(f.read())

mapSourceDirectory('include')
mapSourceDirectory('src')

# Includes which are only reachable in code always disabled by the preprocessor
ignoredIncludes = {
    # Inside #if DEBUG_DUMP_VERIFY, which is always 0 because FORCE_RELEASE is hard-coded to 1
    'src/pathops/SkPathOpsDebug.cpp': [
        'include/core/SkBitmap.h',
        'include/core/SkCanvas.h',
        'include/core/SkPaint.h',
        'include/core/SkRegion.h'
    ]
}
for filePath, ignored in ignoredIncludes.items():
    if filePath in fileDeps:
        fileDeps[filePath] = [dep for dep in fileDeps[filePath] if dep not in ignored]

# Transitive dependencies
def listTransitiveDependencies(filePath, listedDeps, notFoundDeps):
    deps = [ ]
    if filePath not in listedDeps:
        if filePath in fileDeps:
            for dep in fileDeps[filePath]:
                deps.extend(listTransitiveDependencies(dep, listedDeps, notFoundDeps))
            if filePath not in listedDeps:
                deps.append(filePath)
                listedDeps.add(filePath)
        else:
            notFoundDeps.add(filePath)
    return deps

def listDependencies(paths):
    listedDeps = set()
    notFoundDeps = set()
    deps = [ ]
    for path in paths:
        deps.extend(listTransitiveDependencies(path, listedDeps, notFoundDeps))
    print('Not found:', notFoundDeps)
    return deps

# Cherry-pick files
mainDependencies = [
    # Required functionality
    'src/core/SkPath.cpp',
    'src/pathops/SkPathOpsSimplify.cpp',

    # Internal dependencies of the above
    'src/core/SkArenaAlloc.cpp',
    'src/core/SkBezierCurves.cpp',
    'src/core/SkBuffer.cpp',
    'src/core/SkCubics.cpp',
    'src/core/SkContainers.cpp',
    'src/core/SkFloatingPoint.cpp',
    'src/core/SkMalloc.cpp',
    'src/core/SkQuads.cpp',
    'src/core/SkSafeMath.cpp',
    'src/core/SkSemaphore.cpp',
    'src/core/SkTDArray.cpp',
    'src/core/SkThreadID.cpp',
    'src/core/SkUtils.cpp',
    'src/core/SkUTF.cpp',

    'src/core/SkCubicClipper.cpp',
    'src/core/SkEdgeClipper.cpp',
    'src/core/SkGeometry.cpp',
    'src/core/SkIDChangeListener.cpp',
    'src/core/SkLineClipper.cpp',
    'src/core/SkM44.cpp',
    'src/core/SkMatrix.cpp',
    'src/core/SkMatrixInvert.cpp',
    'src/core/SkPathBuilder.cpp',
    'src/core/SkPathData.cpp',
    'src/core/SkPathDump.cpp',
    'src/core/SkPathIter.cpp',
    'src/core/SkPathPriv.cpp',
    'src/core/SkPathRaw.cpp',
    'src/core/SkPathRawShapes.cpp',
    'src/core/SkPoint.cpp',
    'src/core/SkRect.cpp',
    'src/core/SkRRect.cpp',
    'src/core/SkString.cpp',
    'src/core/SkStringUtils.cpp',

    'src/pathops/SkAddIntersections.cpp',
    'src/pathops/SkDConicLineIntersection.cpp',
    'src/pathops/SkDCubicLineIntersection.cpp',
    'src/pathops/SkDLineIntersection.cpp',
    'src/pathops/SkDQuadLineIntersection.cpp',
    'src/pathops/SkIntersections.cpp',
    'src/pathops/SkOpAngle.cpp',
    'src/pathops/SkOpCoincidence.cpp',
    'src/pathops/SkOpContour.cpp',
    'src/pathops/SkOpCubicHull.cpp',
    'src/pathops/SkOpEdgeBuilder.cpp',
    'src/pathops/SkOpSegment.cpp',
    'src/pathops/SkOpSpan.cpp',
    'src/pathops/SkPathOpsCommon.cpp',
    'src/pathops/SkPathOpsConic.cpp',
    'src/pathops/SkPathOpsCubic.cpp',
    'src/pathops/SkPathOpsCurve.cpp',
    'src/pathops/SkPathOpsDebug.cpp',
    'src/pathops/SkPathOpsLine.cpp',
    'src/pathops/SkPathOpsQuad.cpp',
    'src/pathops/SkPathOpsRect.cpp',
    'src/pathops/SkPathOpsTSect.cpp',
    'src/pathops/SkPathOpsTypes.cpp',
    'src/pathops/SkPathOpsWinding.cpp',
    'src/pathops/SkPathWriter.cpp',
    'src/pathops/SkReduceOrder.cpp',

    'src/ports/SkMemory_malloc.cpp'
]

svgParserDependencies = [
    'src/utils/SkParsePath.cpp',
    'src/core/SkData.cpp',
    'src/core/SkStream.cpp',
    'src/pathops/SkPathOpsOp.cpp',
    'src/utils/SkParse.cpp'
]

if withSvgParser:
    mainDependencies.extend(svgParserDependencies)

allDependencies = listDependencies(mainDependencies)

# Modifications of copied source files
def patchFailed(fileName, message):
    print('Error: Failed to patch '+fileName+': '+message)
    print('The Skia source code has probably changed, the patch in get-source.py needs to be updated.')
    sys.exit(1)

def removeBlock(fileName, src, start, end):
    # Removes text from start (inclusive) up to end (exclusive)
    startPos = src.find(start)
    if startPos < 0:
        patchFailed(fileName, 'block start "'+start+'" not found')
    endPos = src.find(end, startPos)
    if endPos < 0:
        patchFailed(fileName, 'block end "'+end+'" not found')
    return src[:startPos]+src[endPos:]

def patchUserConfig(fileName, src):
    # Logging functions are disabled because their implementation is platform-specific
    src, count = re.subn(r'^//\s*#define\s+SkDebugf\(\.\.\.\).*$', '#define SkDebugf(...) ((void) 0)\n#define SkLog(...) ((void) 0)', src, flags=re.MULTILINE)
    if count != 1:
        patchFailed(fileName, 'SkDebugf definition placeholder not found')
    return src

# File system functions declared in SkOSFile.h are implemented in platform-specific files, which are not included
def removeFileSystemCode(fileName, src):
    if fileName == 'src/core/SkData.cpp':
        src = removeBlock(fileName, src, '// assumes fPtr was allocated with sk_fmmap', 'sk_sp<SkData> SkData::MakeWithCString')
    elif fileName == 'src/core/SkStream.cpp':
        separator = '///////////////////////////////////////////////////////////////////////////////\n\n'
        src = removeBlock(fileName, src, 'SkFILEStream::SkFILEStream(', separator+'static sk_sp<SkData> newFromParams')
        src = src.replace(separator+separator+'static sk_sp<SkData> newFromParams', separator+'static sk_sp<SkData> newFromParams', 1)
        src = removeBlock(fileName, src, 'SkFILEWStream::SkFILEWStream(', 'static inline void sk_memcpy_4bytes')
        src = removeBlock(fileName, src, 'static sk_sp<SkData> mmap_filename(', 'namespace SkStreamPriv {')
    with open(os.path.join(srcDir, 'src/core/SkOSFile.h'), 'r', encoding='utf-8') as f:
        osFileFunctions = set(re.findall(r'\b(sk_\w+)\s*\(', f.read()))
    remaining = sorted(fn for fn in osFileFunctions if re.search(r'\b'+fn+r'\s*\(', src))
    if remaining:
        patchFailed(fileName, 'file system functions still referenced: '+', '.join(remaining))
    return src

sourcePatches = {
    'include/config/SkUserConfig.h': patchUserConfig,
    'src/core/SkData.cpp': removeFileSystemCode,
    'src/core/SkStream.cpp': removeFileSystemCode
}

# Copy files and their dependencies
filesCopied = 0
filesSkipped = 0
filesPatched = 0
for dep in allDependencies:
    srcPath = os.path.join(srcDir, dep)
    dstPath = os.path.join(dstDir, dep)
    dstPathDir = os.path.dirname(dstPath)
    os.makedirs(dstPathDir, exist_ok=True)
    if not os.path.exists(dstPath):
        if dep in sourcePatches:
            with open(srcPath, 'r', encoding='utf-8', newline='') as f:
                src = f.read()
            crlf = '\r\n' in src
            src = sourcePatches[dep](dep, src.replace('\r\n', '\n'))
            if crlf:
                src = src.replace('\n', '\r\n')
            with open(dstPath, 'w', encoding='utf-8', newline='') as f:
                f.write(src)
            filesPatched += 1
        else:
            shutil.copy2(srcPath, dstPath)
        filesCopied += 1
    else:
        filesSkipped += 1
missingPatches = [fileName for fileName in sourcePatches if fileName not in allDependencies]
if missingPatches:
    print('Warning: Files to be patched are not among dependencies:', missingPatches)
print('Copied '+str(filesCopied)+' files ('+str(filesSkipped)+' skipped, '+str(filesPatched)+' patched)')
