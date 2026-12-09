#import <Foundation/Foundation.h>
#import <AVFoundation/AVFoundation.h>
#import <Metal/Metal.h>
#import <CoreVideo/CoreVideo.h>
#import <unistd.h>
typedef struct {
    float bounds[4], inserted, seconds, alignment[2];
} Edit;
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

static id<MTLTexture> artwork(id<MTLDevice> device, NSString *dir, NSString *file, int w, int h) {
    NSData *data = [NSData dataWithContentsOfFile:[dir stringByAppendingPathComponent:file]];
    if (data.length != (NSUInteger)w * h * 4)
        return nil;
    MTLTextureDescriptor *desc =
        [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm
                                                           width:w
                                                          height:h
                                                       mipmapped:NO];
    desc.usage = MTLTextureUsageShaderRead;
    id<MTLTexture> tex = [device newTextureWithDescriptor:desc];
    [tex replaceRegion:MTLRegionMake2D(0, 0, w, h)
           mipmapLevel:0
             withBytes:data.bytes
           bytesPerRow:w * 4];
    return tex;
}
int main(int argc, char **argv) {
    @autoreleasepool {
        BOOL march = getenv("S11_MARCH_ONLY") != NULL;
        int first = march ? 5760 : (getenv("S11_CODA_ONLY") ? 15240 : 0),
            end = march ? 9360 : 16500;
        CHECK(argc == 8 || argc == 9, "Expected input, output, shader, bitrate, inserts, insert "
                                      "map, podium track, and optional playback mode");
        BOOL playback = argc == 9 && [@(argv[8]) isEqual:@"playback"];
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
        AVURLAsset *insertAsset = [AVURLAsset URLAssetWithURL:[NSURL fileURLWithPath:@(argv[5])]
                                                      options:nil];
        AVAssetReader *insertReader = [[AVAssetReader alloc] initWithAsset:insertAsset error:&err];
        AVAssetReaderTrackOutput *add = [[AVAssetReaderTrackOutput alloc]
             initWithTrack:[[insertAsset tracksWithMediaType:AVMediaTypeVideo] firstObject]
            outputSettings:attrs];
        add.alwaysCopiesSampleData = NO;
        [insertReader addOutput:add];
        CHECK([insertReader startReading], "Cannot read inserts");
        NSData *mapData = [NSData dataWithContentsOfFile:@(argv[6])],
               *rectData = [NSData dataWithContentsOfFile:@(argv[7])];
        CHECK(mapData.length == 16500 * sizeof(int) && rectData.length == 16500 * 4 * sizeof(float),
              "Invalid edit arrays");
        const int *mapping = mapData.bytes;
        const float *bounds = rectData.bytes;
        int insert = 0;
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
        if (first)
            reader.timeRange = CMTimeRangeMake(CMTimeMake(first, 60), CMTimeMake(end - first, 60));
        [writer addInput:output];
        CHECK([writer startWriting], "Writer failed to start");
        [writer startSessionAtSourceTime:kCMTimeZero];
        CHECK([reader startReading], "Reader failed to start");
        id<MTLDevice> device = MTLCreateSystemDefaultDevice();
        id<MTLCommandQueue> queue = [device newCommandQueue];
        // One asset folder holds earth.rgba, mark.rgba and cardtype.rgba (finish_assets.py,
        // closing.py) and, in its grand/ subfolder, matte.mp4 (occlusion.py). It is S11_ASSETS
        // when set, otherwise the folder of the insert map.
        NSString *dir = getenv("S11_ASSETS") ? @(getenv("S11_ASSETS"))
                                             : [@(argv[6]) stringByDeletingLastPathComponent];
        AVAssetReader *maskReader = nil;
        AVAssetReaderTrackOutput *maskOutput = nil;
        if (march) {
            NSString *mattePath = [dir stringByAppendingPathComponent:@"grand/matte.mp4"];
            if (![[NSFileManager defaultManager] fileExistsAtPath:mattePath])
                mattePath = [dir stringByAppendingPathComponent:@"matte.mp4"];
            NSURL *murl = [NSURL fileURLWithPath:mattePath];
            AVURLAsset *maskAsset = [AVURLAsset URLAssetWithURL:murl options:nil];
            maskReader = [[AVAssetReader alloc] initWithAsset:maskAsset error:&err];
            maskOutput = [[AVAssetReaderTrackOutput alloc]
                 initWithTrack:[[maskAsset tracksWithMediaType:AVMediaTypeVideo] firstObject]
                outputSettings:attrs];
            [maskReader addOutput:maskOutput];
            CHECK([maskReader startReading], "Royal matte unavailable");
        }
        id<MTLTexture> earth = artwork(device, dir, @"earth.rgba", 1920, 1080),
                       mark = artwork(device, dir, @"mark.rgba", 1280, 1280),
                       letters = artwork(device, dir, @"cardtype.rgba", 1920, 1080);
        CHECK(earth && mark && letters, "Missing campaign artwork");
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
        int frame = first;
        while (1) {
            @autoreleasepool {
                CMSampleBufferRef sample = [input copyNextSampleBuffer];
                if (!sample)
                    break;
                CMSampleBufferRef insertFrame = NULL;
                if (mapping[frame] >= 0) {
                    CHECK(mapping[frame] == insert, "Insert order mismatch");
                    insertFrame = [add copyNextSampleBuffer];
                    CHECK(insertFrame, "Incomplete insert track");
                    insert++;
                }
                // Read the matte before the playback skip, like the inserts, so it stays on the
                // source frame clock when odd frames are dropped.
                CMSampleBufferRef silhouette = NULL;
                if (march && frame >= 8922 && frame < 9256) {
                    silhouette = [maskOutput copyNextSampleBuffer];
                    CHECK(silhouette, "Royal silhouette missing");
                }
                if (playback && (frame % 2)) {
                    frame++;
                    if (silhouette)
                        CFRelease(silhouette);
                    if (insertFrame)
                        CFRelease(insertFrame);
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
                CVMetalTextureRef inlay = NULL;
                if (insertFrame) {
                    CHECK(CVMetalTextureCacheCreateTextureFromImage(
                              NULL, cache, CMSampleBufferGetImageBuffer(insertFrame), NULL,
                              MTLPixelFormatBGRA8Unorm, inputW, inputH, 0,
                              &inlay) == kCVReturnSuccess,
                          "Insert texture failed");
                }
                CVMetalTextureRef maskTex = NULL;
                if (silhouette) {
                    CHECK(CVMetalTextureCacheCreateTextureFromImage(
                              NULL, cache, CMSampleBufferGetImageBuffer(silhouette), NULL,
                              MTLPixelFormatBGRA8Unorm, inputW, inputH, 0,
                              &maskTex) == kCVReturnSuccess,
                          "Matte texture unavailable");
                }
                Edit uniforms = {0};
                memcpy(uniforms.bounds, &bounds[4 * frame], 4 * sizeof(float));
                uniforms.inserted = insertFrame ? 1 : 0;
                uniforms.bounds[1] = silhouette ? 1 : 0;
                uniforms.seconds = frame / 60.f;
                id<MTLCommandBuffer> cmd = [queue commandBuffer];
                id<MTLComputeCommandEncoder> pass = [cmd computeCommandEncoder];
                [pass setComputePipelineState:pipeline];
                [pass setTexture:CVMetalTextureGetTexture(a) atIndex:0];
                [pass setTexture:CVMetalTextureGetTexture(b) atIndex:1];
                [pass setTexture:CVMetalTextureGetTexture(inlay ? inlay : a) atIndex:2];
                [pass setTexture:earth atIndex:3];
                [pass setTexture:mark atIndex:4];
                [pass setTexture:letters atIndex:5];
                [pass setTexture:CVMetalTextureGetTexture(maskTex ? maskTex : a) atIndex:6];
                [pass setBytes:&uniforms length:sizeof(uniforms) atIndex:0];
                [pass dispatchThreads:MTLSizeMake(w, h, 1)
                    threadsPerThreadgroup:MTLSizeMake(16, 16, 1)];
                [pass endEncoding];
                [cmd commit];
                [cmd waitUntilCompleted];
                CHECK(cmd.status == MTLCommandBufferStatusCompleted, "Metal command failed");
                CVBufferPropagateAttachments(from, to);
                CHECK([adapter appendPixelBuffer:to
                            withPresentationTime:CMTimeSubtract(pts, CMTimeMake(first, 60))],
                      "Frame append failed");
                if (maskTex)
                    CFRelease(maskTex);
                if (silhouette)
                    CFRelease(silhouette);
                if (inlay)
                    CFRelease(inlay);
                if (insertFrame)
                    CFRelease(insertFrame);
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
        CHECK((first && !march) || (![add copyNextSampleBuffer] &&
                                    insertReader.status == AVAssetReaderStatusCompleted),
              "Unexpected extra insert frames");
        if (march) {
            CMSampleBufferRef extra = [maskOutput copyNextSampleBuffer];
            if (extra)
                CFRelease(extra);
            CHECK(!extra, "Unexpected extra matte frames");
        }
        CHECK(reader.status == AVAssetReaderStatusCompleted, "Source did not fully decode");
        CHECK(frame == end, "Unexpected frame count");
        [writer endSessionAtSourceTime:CMTimeMake(frame - first, 60)];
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
