export const PIANO_LOW = 21;
export const PIANO_HIGH = 108;
export const PIANO_KEY_COUNT = PIANO_HIGH - PIANO_LOW + 1;
export const WHITE_KEY_COUNT = 52;
export const NOTE_COLORS = [
  "#7c6ef5",
  "#5ba4f5",
  "#f5a25b",
  "#5bf5b0",
  "#f55b8a",
  "#a2f55b",
];

export type KeyLayout = {
  pitch: number;
  x: number;
  width: number;
  heightRatio: number;
  isBlack: boolean;
};

const BLACK_PITCH_CLASSES = new Set([1, 3, 6, 8, 10]);

export function isBlackKey(pitch: number): boolean {
  return BLACK_PITCH_CLASSES.has(pitch % 12);
}

export function getNoteColor(pitch: number): string {
  return NOTE_COLORS[pitch % NOTE_COLORS.length];
}

export function getKeyboardLayout(width: number): KeyLayout[] {
  const whiteWidth = width / WHITE_KEY_COUNT;
  const blackWidth = whiteWidth * 0.62;
  const keys: KeyLayout[] = [];
  let whiteIndex = 0;

  for (let pitch = PIANO_LOW; pitch <= PIANO_HIGH; pitch += 1) {
    if (isBlackKey(pitch)) {
      keys.push({
        pitch,
        x: whiteIndex * whiteWidth - blackWidth / 2,
        width: blackWidth,
        heightRatio: 0.62,
        isBlack: true,
      });
    } else {
      keys.push({
        pitch,
        x: whiteIndex * whiteWidth,
        width: whiteWidth,
        heightRatio: 1,
        isBlack: false,
      });
      whiteIndex += 1;
    }
  }

  return keys;
}
