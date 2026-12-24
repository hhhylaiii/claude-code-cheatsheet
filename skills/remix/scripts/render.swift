import AVFoundation

func renderAll(_ engine: AVAudioEngine, to path: String, format: AVAudioFormat, total: AVAudioFramePosition) throws {
    let settings: [String: Any] = [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: format.sampleRate, AVNumberOfChannelsKey: format.channelCount, AVLinearPCMBitDepthKey: 32, AVLinearPCMIsFloatKey: true]
    let out = try AVAudioFile(forWriting: URL(fileURLWithPath: path), settings: settings)
    let buffer = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: 4096)!
    while engine.manualRenderingSampleTime < total {
        let count = min(4096, AVAudioFrameCount(total - engine.manualRenderingSampleTime))
        guard try engine.renderOffline(count, to: buffer) == .success else { throw CocoaError(.fileWriteUnknown) }
        try out.write(from: buffer)
    }
}
