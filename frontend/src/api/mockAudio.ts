// A short two-note chime as a WAV file. In mock mode it stands in for the
// spoken Tamil verdict, so playback, replay and autoplay can be tried without
// a speech service.

function toBase64(bytes: Uint8Array): string {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary);
}

export function makeChimeBase64(): string {
  const sampleRate = 16000;
  const notes = [
    { hz: 523.25, seconds: 0.22 },
    { hz: 659.25, seconds: 0.3 },
  ];
  const total = Math.round(notes.reduce((sum, n) => sum + n.seconds, 0) * sampleRate);
  const buffer = new ArrayBuffer(44 + total * 2);
  const view = new DataView(buffer);
  const write = (offset: number, text: string) => {
    for (let i = 0; i < text.length; i += 1) view.setUint8(offset + i, text.charCodeAt(i));
  };
  write(0, "RIFF");
  view.setUint32(4, 36 + total * 2, true);
  write(8, "WAVE");
  write(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  write(36, "data");
  view.setUint32(40, total * 2, true);

  let index = 0;
  for (const note of notes) {
    const length = Math.round(note.seconds * sampleRate);
    for (let i = 0; i < length; i += 1) {
      const fade = Math.min(1, i / 400, (length - i) / 1600);
      const sample = Math.sin((2 * Math.PI * note.hz * i) / sampleRate) * 0.25 * fade;
      view.setInt16(44 + index * 2, Math.round(sample * 32767), true);
      index += 1;
    }
  }
  return toBase64(new Uint8Array(buffer));
}
