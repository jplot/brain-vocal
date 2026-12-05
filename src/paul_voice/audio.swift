import AVFoundation
import Foundation

// Usage: audio <fifo>
// stdout: microphone as float32 24 kHz mono. fifo: sound to play, same format.
// stdin: "stop" cuts playback, end of stdin stops the program. stderr: "empty" once everything has been played.
guard CommandLine.arguments.count == 2 else { fatalError("usage: audio <fifo>") }

let engine = AVAudioEngine()
let input = engine.inputNode
let output = engine.outputNode
try input.setVoiceProcessingEnabled(true)

let player = AVAudioPlayerNode()
engine.attach(player)
let format24 = AVAudioFormat(commonFormat: .pcmFormatFloat32, sampleRate: 24000, channels: 1, interleaved: false)!
// Without this connection, start fails with -10875; read after mainMixerNode, the output format is invalid (probe of 2026-11-03).
let speakerFormat = output.outputFormat(forBus: 0)
engine.connect(engine.mainMixerNode, to: output, format: speakerFormat)
engine.connect(player, to: engine.mainMixerNode, format: format24)

let micFormat = input.outputFormat(forBus: 0)
let converter = AVAudioConverter(from: micFormat, to: format24)!
// Voice processing announces 9 channels: the processed sound is on the first.
converter.channelMap = [0]
input.installTap(onBus: 0, bufferSize: 1920, format: micFormat) { buffer, _ in
    let capacity = AVAudioFrameCount(Double(buffer.frameLength) * 24000 / micFormat.sampleRate) + 64
    guard let converted = AVAudioPCMBuffer(pcmFormat: format24, frameCapacity: capacity) else { return }
    var given = false
    var error: NSError?
    converter.convert(to: converted, error: &error) { _, status in
        if given { status.pointee = .noDataNow; return nil }
        given = true
        status.pointee = .haveData
        return buffer
    }
    guard converted.frameLength > 0, let channel = converted.floatChannelData?[0] else { return }
    FileHandle.standardOutput.write(Data(bytes: channel, count: Int(converted.frameLength) * 4))
}

engine.prepare()
try engine.start()
player.play()

let state = DispatchQueue(label: "state")
var pending = 0
var generation = 0

func signalEmpty() {
    FileHandle.standardError.write("empty\n".data(using: .utf8)!)
}

Thread.detachNewThread {
    guard let fifo = FileHandle(forReadingAtPath: CommandLine.arguments[1]) else { fatalError("fifo") }
    var rest = Data()
    while true {
        let chunk = fifo.availableData
        if chunk.isEmpty { return }
        rest.append(chunk)
        let samples = rest.count / 4
        if samples == 0 { continue }
        guard let buffer = AVAudioPCMBuffer(pcmFormat: format24, frameCapacity: AVAudioFrameCount(samples)) else { continue }
        buffer.frameLength = AVAudioFrameCount(samples)
        _ = rest.withUnsafeBytes { memcpy(buffer.floatChannelData![0], $0.baseAddress!, samples * 4) }
        rest.removeFirst(samples * 4)
        let g = state.sync { () -> Int in
            pending += 1
            return generation
        }
        player.scheduleBuffer(buffer, completionCallbackType: .dataPlayedBack) { _ in
            state.async {
                guard g == generation else { return }
                pending -= 1
                if pending == 0 { signalEmpty() }
            }
        }
    }
}

while let line = readLine() {
    if line == "stop" {
        state.sync {
            generation += 1
            pending = 0
        }
        player.stop()
        player.play()
        signalEmpty()
    }
}
input.removeTap(onBus: 0)
engine.stop()
