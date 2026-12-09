#import <Foundation/Foundation.h>
#import <AVFoundation/AVFoundation.h>
#import <Metal/Metal.h>
#import <CoreVideo/CoreVideo.h>
#import <unistd.h>
typedef struct {
    float stage, earth, procession, daylight, titles, head, coda, lettering;
} Shot;
static double smooth(double v) {
    v = fmin(1, fmax(0, v));
    return v * v * (3 - 2 * v);
}
static float gate(double t, double a, double b) {
    return smooth((t - a) / .29) * smooth((b - t) / .29);
}
static float ranges(double t, const double a[][2], int n) {
    float gain = 0;
    for (int i = 0; i < n; i++)
        gain = fmax(gain, gate(t, a[i][0], a[i][1]));
    return gain;
}
static Shot cue(double t) {
    const double ensembles[][2] = {
        {21.5, 31.1},   {77.46, 86.7},    {97.7, 99.4},  {105.14, 108.4}, {117, 125.92},
        {160.6, 161.7}, {162.86, 165.16}, {183, 188.27}, {199.62, 200.7}, {205.98, 211.6},
        {218.1, 220.2}, {238.8, 242.5},   {244.8, 251.7}};
    const double phrases[][2] = {
        {53.94, 61.2},   {70.54, 79.9},   {82.08, 86.6},   {100.26, 103.75}, {105.14, 109.4},
        {133.77, 139.2}, {150.23, 160.3}, {162.86, 167.6}, {180.7, 184.2},   {184.65, 189.1},
        {201.73, 206.2}, {209.42, 214},   {218.1, 223},    {224.03, 236},    {238.93, 245.8}};
    Shot s = {0};
    s.stage = ranges(t, ensembles, sizeof(ensembles) / sizeof(*ensembles));
    s.earth =
        gate(t, 41.6, 53.8) + gate(t, 70.54, 74.7) + gate(t, 75.2, 77.46) + gate(t, 224.03, 238.8);
    s.procession = gate(t, 130.29, 162.6);
    s.daylight = gate(t, 197.2, 224.03);
    s.head = 1. - smooth((t - 11.6) / .6);
    s.coda = smooth((t - 253.8) / .8);
    s.lettering = ranges(t, phrases, sizeof(phrases) / sizeof(*phrases));
    return s;
}
// Set once the writer owns the output file, so any later failure cancels the encode and
// removes the partial file instead of leaving it behind.
static AVAssetWriter *openWriter;
static int fail(const char *message) {
    if (message)
        fprintf(stderr, "%s\n", message);
    if (openWriter) {
        if (openWriter.status == AVAssetWriterStatusWriting)
            [openWriter cancelWriting];
        [[NSFileManager defaultManager] removeItemAtURL:openWriter.outputURL error:nil];
        openWriter = nil;
    }
    return 1;
}
#define CHECK(V, M)                                                                                \
    if (!(V)) {                                                                                    \
        return fail(M);                                                                            \
    }
int main(int argc, char **argv) {
    @autoreleasepool {
        CHECK(argc == 5 || argc == 6,
              "Expected source, output, metal shader, bitrate, and optional playback mode");
        BOOL playback = argc == 6 && [@(argv[5]) isEqual:@"playback"];
        NSURL *src = [NSURL fileURLWithPath:@(argv[1])], *dst = [NSURL fileURLWithPath:@(argv[2])];
        AVURLAsset *asset =
            [AVURLAsset URLAssetWithURL:src
                                options:@{
                                    AVURLAssetPreferPreciseDurationAndTimingKey : @YES
                                }];
        AVAssetTrack *video = [[asset tracksWithMediaType:AVMediaTypeVideo] firstObject];
        NSError *err = nil;
        AVAssetReader *reader = [[AVAssetReader alloc] initWithAsset:asset error:&err];
        NSDictionary *attrs = @{
            (id)kCVPixelBufferPixelFormatTypeKey : @(kCVPixelFormatType_32BGRA),
            (id)kCVPixelBufferMetalCompatibilityKey : @YES,
            (id)kCVPixelBufferIOSurfacePropertiesKey : @{}
        };
        AVAssetReaderTrackOutput *input = [[AVAssetReaderTrackOutput alloc] initWithTrack:video
                                                                           outputSettings:attrs];
        input.alwaysCopiesSampleData = NO;
        [reader addOutput:input];
        int inputW = (int)video.naturalSize.width, inputH = (int)video.naturalSize.height;
        int w = playback ? 1280 : inputW, h = playback ? 720 : inputH;
        AVAssetWriter *writer = [[AVAssetWriter alloc] initWithURL:dst
                                                          fileType:AVFileTypeMPEG4
                                                             error:&err];
        CHECK(writer, "Video writer open failed");
        openWriter = writer;
        NSDictionary *color = @{
            AVVideoColorPrimariesKey : AVVideoColorPrimaries_ITU_R_709_2,
            AVVideoTransferFunctionKey : AVVideoTransferFunction_ITU_R_709_2,
            AVVideoYCbCrMatrixKey : AVVideoYCbCrMatrix_ITU_R_709_2
        };
        NSDictionary *settings = @{
            AVVideoCodecKey : AVVideoCodecTypeH264,
            AVVideoWidthKey : @(w),
            AVVideoHeightKey : @(h),
            AVVideoColorPropertiesKey : color,
            AVVideoCompressionPropertiesKey : @{
                AVVideoAverageBitRateKey : @(atoi(argv[4])),
                AVVideoMaxKeyFrameIntervalKey : @120,
                AVVideoExpectedSourceFrameRateKey : @(playback ? 30 : 60),
                AVVideoAllowFrameReorderingKey : @NO,
                AVVideoProfileLevelKey : AVVideoProfileLevelH264HighAutoLevel
            }
        };
        AVAssetWriterInput *output = [[AVAssetWriterInput alloc] initWithMediaType:AVMediaTypeVideo
                                                                    outputSettings:settings];
        output.mediaTimeScale = 60000;
        NSMutableDictionary *outAttrs = [attrs mutableCopy];
        outAttrs[(id)kCVPixelBufferWidthKey] = @(w);
        outAttrs[(id)kCVPixelBufferHeightKey] = @(h);
        AVAssetWriterInputPixelBufferAdaptor *adapter =
            [[AVAssetWriterInputPixelBufferAdaptor alloc] initWithAssetWriterInput:output
                                                       sourcePixelBufferAttributes:outAttrs];
        [writer addInput:output];
        CHECK([writer startWriting], "Writer failed to start");
        [writer startSessionAtSourceTime:kCMTimeZero];
        CHECK([reader startReading], "Reader failed to start");
        id<MTLDevice> device = MTLCreateSystemDefaultDevice();
        id<MTLCommandQueue> queue = [device newCommandQueue];
        NSString *shader = [NSString stringWithContentsOfFile:@(argv[3])
                                                     encoding:NSUTF8StringEncoding
                                                        error:&err];
        id<MTLLibrary> lib = [device newLibraryWithSource:shader options:nil error:&err];
        if (!lib) {
            NSLog(@"%@", err);
            return fail(NULL);
        }
        id<MTLComputePipelineState> pipeline =
            [device newComputePipelineStateWithFunction:[lib newFunctionWithName:@"finishFrame"]
                                                  error:&err];
        CHECK(pipeline, "Metal pipeline failed");
        CVMetalTextureCacheRef cache;
        CHECK(CVMetalTextureCacheCreate(NULL, NULL, device, NULL, &cache) == kCVReturnSuccess,
              "Texture cache unavailable");
        int frame = 0;
        while (1) {
            @autoreleasepool {
                CMSampleBufferRef sample = [input copyNextSampleBuffer];
                if (!sample)
                    break;
                if (playback && (frame % 2)) {
                    frame++;
                    CFRelease(sample);
                    continue;
                }
                CVPixelBufferRef from = CMSampleBufferGetImageBuffer(sample), to = NULL;
                while (!output.readyForMoreMediaData) {
                    CHECK(writer.status == AVAssetWriterStatusWriting, "Encoder stopped");
                    usleep(900);
                }
                CHECK(CVPixelBufferPoolCreatePixelBuffer(NULL, adapter.pixelBufferPool, &to) ==
                          kCVReturnSuccess,
                      "Encoder pool failed");
                CVMetalTextureRef a = NULL, b = NULL;
                CHECK(CVMetalTextureCacheCreateTextureFromImage(NULL, cache, from, NULL,
                                                                MTLPixelFormatBGRA8Unorm, inputW,
                                                                inputH, 0, &a) == kCVReturnSuccess,
                      "Input texture unavailable");
                CHECK(CVMetalTextureCacheCreateTextureFromImage(NULL, cache, to, NULL,
                                                                MTLPixelFormatBGRA8Unorm, w, h, 0,
                                                                &b) == kCVReturnSuccess,
                      "Output texture unavailable");
                CMTime pts = CMSampleBufferGetPresentationTimeStamp(sample);
                CHECK(fabs(CMTimeGetSeconds(pts) - frame / 60.) < .0001, "Unexpected input timing");
                Shot uniforms = cue(frame / 60.);
                id<MTLCommandBuffer> cmd = [queue commandBuffer];
                id<MTLComputeCommandEncoder> pass = [cmd computeCommandEncoder];
                [pass setComputePipelineState:pipeline];
                [pass setTexture:CVMetalTextureGetTexture(a) atIndex:0];
                [pass setTexture:CVMetalTextureGetTexture(b) atIndex:1];
                [pass setBytes:&uniforms length:sizeof(uniforms) atIndex:0];
                [pass dispatchThreads:MTLSizeMake(w, h, 1)
                    threadsPerThreadgroup:MTLSizeMake(16, 16, 1)];
                [pass endEncoding];
                [cmd commit];
                [cmd waitUntilCompleted];
                CHECK(cmd.status == MTLCommandBufferStatusCompleted, "Metal command failed");
                CVBufferPropagateAttachments(from, to);
                CHECK([adapter appendPixelBuffer:to withPresentationTime:pts],
                      "Frame append failed");
                CFRelease(a);
                CFRelease(b);
                CVPixelBufferRelease(to);
                CFRelease(sample);
                frame++;
                if (frame % 1800 == 0) {
                    printf("%d frames\n", frame);
                    fflush(stdout);
                    CVMetalTextureCacheFlush(cache, 0);
                }
            }
        }
        CHECK(reader.status == AVAssetReaderStatusCompleted, "Source did not fully decode");
        CHECK(frame == 16500, "Unexpected frame count");
        [writer endSessionAtSourceTime:CMTimeMake(frame, 60)];
        [output markAsFinished];
        dispatch_semaphore_t sem = dispatch_semaphore_create(0);
        [writer finishWritingWithCompletionHandler:^{
          dispatch_semaphore_signal(sem);
        }];
        dispatch_semaphore_wait(sem, DISPATCH_TIME_FOREVER);
        if (writer.status != AVAssetWriterStatusCompleted) {
            NSLog(@"%@", writer.error);
            return fail(NULL);
        }
        CFRelease(cache);
        printf("Completed %d frames\n", frame);
    }
    return 0;
}
