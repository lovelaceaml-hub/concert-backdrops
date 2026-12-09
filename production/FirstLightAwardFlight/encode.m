#import <AVFoundation/AVFoundation.h>
#import <VideoToolbox/VideoToolbox.h>
#import <OpenGL/gl3.h>
#import <OpenGL/OpenGL.h>
#import <OpenGL/CGLIOSurface.h>
#import <IOSurface/IOSurface.h>
#include <unistd.h>

static AVAssetWriter *writer;
static AVAssetWriterInput *track;
static AVAssetWriterInputPixelBufferAdaptor *adapter;
static int width, height, frame;
static GLuint fbo, textureName;

int startFilm(const char *filename, int w, int h) {
    @autoreleasepool {
        width = w;
        height = h;
        frame = 0;
        NSURL *url = [NSURL fileURLWithPath:[NSString stringWithUTF8String:filename]];
        NSError *err = nil;
        writer = [[AVAssetWriter alloc] initWithURL:url fileType:AVFileTypeMPEG4 error:&err];
        if (!writer) {
            NSLog(@"%@", err);
            return -1;
        }
        NSDictionary *opts = @{
            AVVideoCodecKey : AVVideoCodecTypeH264,
            AVVideoWidthKey : @(w),
            AVVideoHeightKey : @(h),
            AVVideoColorPropertiesKey : @{
                AVVideoColorPrimariesKey : AVVideoColorPrimaries_ITU_R_709_2,
                AVVideoTransferFunctionKey : AVVideoTransferFunction_ITU_R_709_2,
                AVVideoYCbCrMatrixKey : AVVideoYCbCrMatrix_ITU_R_709_2
            },
            AVVideoCompressionPropertiesKey : @{
                AVVideoAverageBitRateKey : @25000000,
                AVVideoMaxKeyFrameIntervalKey : @120,
                AVVideoExpectedSourceFrameRateKey : @60,
                AVVideoAllowFrameReorderingKey : @NO,
                AVVideoProfileLevelKey : AVVideoProfileLevelH264HighAutoLevel
            }
        };
        track = [AVAssetWriterInput assetWriterInputWithMediaType:AVMediaTypeVideo
                                                   outputSettings:opts];
        track.mediaTimeScale = 15360;
        track.expectsMediaDataInRealTime = NO;
        NSDictionary *attrs = @{
            (id)kCVPixelBufferPixelFormatTypeKey : @(kCVPixelFormatType_32BGRA),
            (id)kCVPixelBufferWidthKey : @(w),
            (id)kCVPixelBufferHeightKey : @(h),
            (id)kCVPixelBufferOpenGLCompatibilityKey : @YES,
            (id)kCVPixelBufferIOSurfacePropertiesKey : @{}
        };
        adapter = [AVAssetWriterInputPixelBufferAdaptor
            assetWriterInputPixelBufferAdaptorWithAssetWriterInput:track
                                       sourcePixelBufferAttributes:attrs];
        [writer addInput:track];
        if (![writer startWriting]) {
            NSLog(@"%@", writer.error);
            return -2;
        }
        [writer startSessionAtSourceTime:kCMTimeZero];
        glGenFramebuffers(1, &fbo);
        glGenTextures(1, &textureName);
        return 0;
    }
}
int submitFilmFrame(unsigned int source) {
    @autoreleasepool {
        while (!track.readyForMoreMediaData) {
            if (writer.status != AVAssetWriterStatusWriting) {
                NSLog(@"%@", writer.error);
                return -1;
            }
            usleep(1200);
        }
        CVPixelBufferRef pb = NULL;
        if (CVPixelBufferPoolCreatePixelBuffer(NULL, adapter.pixelBufferPool, &pb) !=
            kCVReturnSuccess)
            return -2;
        glBindTexture(GL_TEXTURE_RECTANGLE, textureName);
        CGLError bind = CGLTexImageIOSurface2D(
            CGLGetCurrentContext(), GL_TEXTURE_RECTANGLE, GL_RGBA8, width, height, GL_BGRA,
            GL_UNSIGNED_INT_8_8_8_8_REV, CVPixelBufferGetIOSurface(pb), 0);
        if (bind != kCGLNoError) {
            fprintf(stderr, "CGL error %d\n", bind);
            CVPixelBufferRelease(pb);
            return -3;
        }
        glBindFramebuffer(GL_DRAW_FRAMEBUFFER, fbo);
        glFramebufferTexture2D(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_RECTANGLE,
                               textureName, 0);
        if (glCheckFramebufferStatus(GL_DRAW_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) {
            CVPixelBufferRelease(pb);
            return -4;
        }
        glBindFramebuffer(GL_READ_FRAMEBUFFER, source);
        glBlitFramebuffer(0, height, width, 0, 0, 0, width, height, GL_COLOR_BUFFER_BIT,
                          GL_NEAREST);
        glFinish();
        glBindFramebuffer(GL_FRAMEBUFFER, source);
        CVBufferSetAttachment(pb, kCVImageBufferColorPrimariesKey,
                              kCVImageBufferColorPrimaries_ITU_R_709_2,
                              kCVAttachmentMode_ShouldPropagate);
        CVBufferSetAttachment(pb, kCVImageBufferTransferFunctionKey,
                              kCVImageBufferTransferFunction_ITU_R_709_2,
                              kCVAttachmentMode_ShouldPropagate);
        CVBufferSetAttachment(pb, kCVImageBufferYCbCrMatrixKey,
                              kCVImageBufferYCbCrMatrix_ITU_R_709_2,
                              kCVAttachmentMode_ShouldPropagate);
        BOOL ok = [adapter appendPixelBuffer:pb withPresentationTime:CMTimeMake(frame, 60)];
        CVPixelBufferRelease(pb);
        if (!ok) {
            NSLog(@"%@", writer.error);
            return -5;
        }
        frame++;
        return 0;
    }
}
int endFilm() {
    @autoreleasepool {
        [writer endSessionAtSourceTime:CMTimeMake(frame, 60)];
        [track markAsFinished];
        dispatch_semaphore_t done = dispatch_semaphore_create(0);
        [writer finishWritingWithCompletionHandler:^{
          dispatch_semaphore_signal(done);
        }];
        dispatch_semaphore_wait(done, DISPATCH_TIME_FOREVER);
        int ok = writer.status == AVAssetWriterStatusCompleted;
        if (!ok)
            NSLog(@"%@", writer.error);
        glDeleteTextures(1, &textureName);
        glDeleteFramebuffers(1, &fbo);
        writer = nil;
        track = nil;
        adapter = nil;
        return ok ? 0 : -1;
    }
}
