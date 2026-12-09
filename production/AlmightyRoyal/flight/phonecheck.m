#import <AVFoundation/AVFoundation.h>
#import <CoreVideo/CoreVideo.h>
int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc < 3)
            return 2;
        AVURLAsset *asset = [AVURLAsset URLAssetWithURL:[NSURL fileURLWithPath:@(argv[1])]
                                                options:nil];
        for (NSString *type in @[ AVMediaTypeVideo, AVMediaTypeAudio ]) {
            NSError *error = nil;
            AVAssetReader *reader = [AVAssetReader assetReaderWithAsset:asset error:&error];
            dispatch_semaphore_t ready = dispatch_semaphore_create(0);
            __block AVAssetTrack *track = nil;
            [asset loadTracksWithMediaType:type
                         completionHandler:^(NSArray<AVAssetTrack *> *tracks, NSError *loadError) {
                           if (loadError)
                               NSLog(@"%@", loadError);
                           track = tracks.firstObject;
                           dispatch_semaphore_signal(ready);
                         }];
            dispatch_semaphore_wait(ready, DISPATCH_TIME_FOREVER);
            if (!reader || !track)
                return 3;
            BOOL video = [type isEqualToString:AVMediaTypeVideo];
            NSDictionary *settings = video ? @{
                (id)kCVPixelBufferPixelFormatTypeKey :
                    @(kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange)
            }
                                           : @{AVFormatIDKey : @(kAudioFormatLinearPCM)};
            AVAssetReaderTrackOutput *output =
                [AVAssetReaderTrackOutput assetReaderTrackOutputWithTrack:track
                                                           outputSettings:settings];
            output.alwaysCopiesSampleData = NO;
            [reader addOutput:output];
            if (![reader startReading])
                return 4;
            long count = 0;
            CMSampleBufferRef buf;
            while ((buf = [output copyNextSampleBuffer])) {
                count += CMSampleBufferGetNumSamples(buf);
                CFRelease(buf);
            }
            NSLog(@"%@ %ld decoded", type, count);
            if (reader.status != AVAssetReaderStatusCompleted ||
                (video ? count != atol(argv[2]) : count == 0))
                return 5;
        }
        return 0;
    }
}
