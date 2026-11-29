import { getKeyboardLayout, getNoteColor } from "../keyboard";

type PianoKeyboardProps = {
  activePitches: number[];
  width: number;
  height?: number;
};

export function PianoKeyboard({ activePitches, width, height = 80 }: PianoKeyboardProps) {
  const layout = getKeyboardLayout(width);
  const active = new Set(activePitches);
  const whiteKeys = layout.filter((key) => !key.isBlack);
  const blackKeys = layout.filter((key) => key.isBlack);

  return (
    <svg
      aria-label="Piano keyboard"
      className="block border-t border-zinc-950/40 bg-zinc-950"
      height={height}
      role="img"
      viewBox={`0 0 ${width} ${height}`}
      width={width}
    >
      {whiteKeys.map((key) => {
        const isActive = active.has(key.pitch);
        return (
          <rect
            key={key.pitch}
            x={key.x}
            y={0}
            width={key.width}
            height={height}
            fill={isActive ? getNoteColor(key.pitch) : "#fafafa"}
            stroke="#d4d4d8"
            strokeWidth={1}
          />
        );
      })}

      {whiteKeys
        .filter((key) => key.pitch % 12 === 0)
        .map((key) => (
          <line
            key={`octave-${key.pitch}`}
            x1={key.x}
            x2={key.x}
            y1={0}
            y2={height}
            stroke="#a1a1aa"
            strokeWidth={key.pitch === 60 ? 2 : 1}
          />
        ))}

      {blackKeys.map((key) => {
        const isActive = active.has(key.pitch);
        return (
          <rect
            key={key.pitch}
            x={key.x}
            y={0}
            width={key.width}
            height={height * key.heightRatio}
            rx={2}
            fill={isActive ? getNoteColor(key.pitch) : "#27272a"}
            stroke="#18181b"
            strokeWidth={1}
          />
        );
      })}

      {(() => {
        const middleC = layout.find((key) => key.pitch === 60);
        if (!middleC) {
          return null;
        }

        return (
          <g>
            <circle cx={middleC.x + middleC.width / 2} cy={height - 15} r={3} fill="#27272a" />
            <text
              x={middleC.x + middleC.width / 2}
              y={height - 24}
              textAnchor="middle"
              fontSize={9}
              fill="#52525b"
            >
              C4
            </text>
          </g>
        );
      })()}
    </svg>
  );
}
