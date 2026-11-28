// One audio element at a time. A new playback stops the previous one.

let current: HTMLAudioElement | null = null;

export function stopAudio(): void {
  if (current) {
    current.pause();
    current = null;
  }
}

/**
 * Plays base64 WAV audio. Resolves false when the browser refuses (for
 * example autoplay blocked); the replay button then lets the user start it.
 */
export async function playBase64(b64: string): Promise<boolean> {
  stopAudio();
  try {
    const audio = new Audio(`data:audio/wav;base64,${b64}`);
    current = audio;
    await audio.play();
    return true;
  } catch (error) {
    console.warn("Audio playback did not start:", error);
    return false;
  }
}
