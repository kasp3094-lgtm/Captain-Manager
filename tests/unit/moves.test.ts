import { describe, expect, it } from 'vitest';
import { POSING, sample, type Clip } from '../../src/render/crew/moves';
import { BONE, Pose, SIDES } from '../../src/render/crew/skeleton';
import { bones, moveNames, moves, rest } from './support/crew';

const pose = new Pose(rest.length / 3);

/** How far the back leans forward, from the hips to the neck, all through a movement (degrees). */
function lean(clip: Clip): { least: number; most: number } {
  const all: number[] = [];
  for (let f = 0; f < clip.frames; f++) {
    pose.rest();
    sample(clip, f / clip.fps, rest, pose);
    bones.solve(pose);
    const [hips, neck] = [BONE.pelvis * 3, BONE.neck * 3];
    const ahead = bones.at[neck + 2]! - bones.at[hips + 2]!;
    const up = bones.at[neck + 1]! - bones.at[hips + 1]!;
    all.push((Math.atan2(ahead, up) * 180) / Math.PI);
  }
  return { least: Math.min(...all), most: Math.max(...all) };
}

describe('the recorded movements', () => {
  it('has something for everything people do', () => {
    const families = [
      ...['stand', 'sit', 'walk', 'stroll', 'hurry', 'run', 'lie'],
      ...['talk', 'chat', 'wave', 'laugh', 'stretch', 'box'],
    ];
    for (const family of families) expect(moves.family(family), family).not.toHaveLength(0);
  });

  it('keeps people who just stand there upright: nobody bows to the wall', () => {
    for (const name of moves.family('stand')) {
      const { least, most } = lean(moves.get(name));
      expect(least, name).toBeGreaterThan(-10);
      expect(most, name).toBeLessThan(15);
    }
  });

  it('keeps people who just sit there out of their plates and screens', () => {
    for (const name of moves.family('sit')) {
      const { least, most } = lean(moves.get(name));
      expect(least, name).toBeGreaterThan(-30);
      expect(most, name).toBeLessThan(35);
    }
  });

  it('has people stand still for their picture: hands down, head over the feet', () => {
    expect(moves.family('stand')).toContain(POSING);
    const clip = moves.get(POSING);
    for (let f = 0; f < clip.frames; f++) {
      pose.rest();
      sample(clip, f / clip.fps, rest, pose);
      bones.solve(pose);
      const [x, y] = [bones.at[BONE.head * 3]!, bones.at[BONE.head * 3 + 1]!];
      expect(Math.abs(x)).toBeLessThan(0.08);
      for (const side of SIDES) expect(y - bones.at[side.hand * 3 + 1]!).toBeGreaterThan(0.5);
    }
  });

  it('keeps hands out of faces, whichever way the head turns', () => {
    let inside = 0;
    for (const name of moveNames) {
      const clip = moves.get(name);
      if (clip.kind === 'lie') continue;
      for (let f = 0; f < clip.frames; f += 2)
        for (const look of [-0.7, 0, 0.7]) {
          pose.rest();
          sample(clip, f / clip.fps, rest, pose);
          pose.add(BONE.head, 0, 1, 0, look);
          bones.solve(pose);
          for (const side of SIDES) {
            if (bones.inHead(side) < 0.9) inside++;
            bones.clear(pose, side);
            expect(bones.inHead(side), `${name} at ${f}, looking ${look}`).toBeGreaterThan(0.93);
          }
        }
    }
    // The recordings do have hands on chins.
    expect(inside).toBeGreaterThan(50);
  });

  it('goes round without a jump', () => {
    const at = (clip: Clip, frame: number) => {
      pose.rest();
      sample(clip, frame / clip.fps, rest, pose);
      bones.solve(pose);
      return Array.from(bones.at.subarray(BONE.head * 3, BONE.head * 3 + 3));
    };
    for (const name of moveNames) {
      const clip = moves.get(name);
      if (clip.kind === 'talk' || clip.kind === 'lie') continue;
      const [first, last] = [at(clip, 0), at(clip, clip.frames - 1)];
      const jump = Math.hypot(...first.map((v, k) => v - last[k]!));
      expect(jump, name).toBeLessThan(0.15);
    }
  });
});
