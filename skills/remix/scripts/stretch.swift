import AVFoundation

let args = CommandLine.arguments
let file = try AVAudioFile(forReading: URL(fileURLWithPath: args[1]))
let format = file.processingFormat, rate = Double(args[4])!
let engine = AVAudioEngine(), player = AVAudioPlayerNode(), pitch = AVAudioUnitTimePitch()
pitch.pitch = Float(args[3])!
pitch.rate = Float(rate)
pitch.overlap = 16
engine.attach(player)
engine.attach(pitch)
engine.connect(player, to: pitch, format: format)
engine.connect(pitch, to: engine.mainMixerNode, format: format)
try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: 4096)
try engine.start()
player.scheduleFile(file, at: nil)
player.play()
try renderAll(engine, to: args[2], format: format, total: AVAudioFramePosition(Double(file.length) / rate) + 44100)
