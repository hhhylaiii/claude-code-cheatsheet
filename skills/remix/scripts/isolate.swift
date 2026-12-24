import AVFoundation
import AudioToolbox

let args = CommandLine.arguments
let file = try AVAudioFile(forReading: URL(fileURLWithPath: args[1]))
let format = file.processingFormat
let isolation = AudioComponentDescription(componentType: kAudioUnitType_Effect, componentSubType: 0x766f6973, componentManufacturer: kAudioUnitManufacturer_Apple, componentFlags: 0, componentFlagsMask: 0)
let engine = AVAudioEngine(), player = AVAudioPlayerNode(), effect = AVAudioUnitEffect(audioComponentDescription: isolation)
engine.attach(player)
engine.attach(effect)
engine.connect(player, to: effect, format: format)
engine.connect(effect, to: engine.mainMixerNode, format: format)
AudioUnitSetParameter(effect.audioUnit, 1, kAudioUnitScope_Global, 0, 0, 0)
try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: 4096)
try engine.start()
player.scheduleFile(file, at: nil)
player.play()
try renderAll(engine, to: args[2], format: format, total: file.length + AVAudioFramePosition(format.sampleRate))
