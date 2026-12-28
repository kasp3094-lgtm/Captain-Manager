import { describe, expect, it } from 'vitest';
import { parseLaunchParams } from '../../src/play/params';

describe('parseLaunchParams', () => {
  it('defaults to a normal game', () => {
    const params = parseLaunchParams('');
    expect(params).toMatchObject({
      debug: false,
      seed: null,
      cam: null,
      autostart: false,
      showUi: true,
      time: null,
      timeScale: 1,
      dialog: null,
      background: null,
      event: null,
      film: null,
      quality: null,
      scale: null,
    });
  });

  it('reads a start time on the 24-hour clock', () => {
    expect(parseLaunchParams('?time=1555').time).toBe(15 * 60 + 55);
    expect(parseLaunchParams('?time=07:05').time).toBe(7 * 60 + 5);
    expect(parseLaunchParams('?time=2400').time).toBeNull();
    expect(parseLaunchParams('?time=7').time).toBeNull();
  });

  it('reads a time scale, 0 to freeze', () => {
    expect(parseLaunchParams('?timescale=20').timeScale).toBe(20);
    expect(parseLaunchParams('?timescale=0').timeScale).toBe(0);
    expect(parseLaunchParams('?timescale=0.5').timeScale).toBe(0.5);
    expect(parseLaunchParams('?timescale=-3').timeScale).toBe(1);
    expect(parseLaunchParams('?timescale=9999').timeScale).toBe(1);
  });

  it('reads an event id', () => {
    expect(parseLaunchParams('?event=stranded-trader').event).toBe('stranded-trader');
    expect(parseLaunchParams('?event=../x').event).toBeNull();
  });

  it('reads which shot the film begins with', () => {
    expect(parseLaunchParams('?film=wreck').film).toBe('wreck');
    expect(parseLaunchParams('?film').film).toBe('');
    expect(parseLaunchParams('?film=off').film).toBeNull();
  });

  it('reads where the captain comes from', () => {
    expect(parseLaunchParams('?background=reach-born').background).toBe('reach-born');
    expect(parseLaunchParams('?background=').background).toBeNull();
  });

  it('reads a dialog entry id', () => {
    expect(parseLaunchParams('?dialog=mess-coffee').dialog).toBe('mess-coffee');
    expect(parseLaunchParams('?dialog=Mess Coffee').dialog).toBeNull();
  });

  it('turns debug on with or without a value', () => {
    expect(parseLaunchParams('?debug').debug).toBe(true);
    expect(parseLaunchParams('?debug=1').debug).toBe(true);
  });

  it('treats off-values as absent', () => {
    for (const off of ['0', 'false', 'off', 'no', 'OFF']) {
      expect(parseLaunchParams(`?debug=${off}`).debug).toBe(false);
      expect(parseLaunchParams(`?autostart=${off}`).autostart).toBe(false);
      expect(parseLaunchParams(`?noui=${off}`).showUi).toBe(true);
    }
  });

  it('reads a picture quality and scale', () => {
    expect(parseLaunchParams('?quality=low&scale=0.4')).toMatchObject({
      quality: 'low',
      scale: 0.4,
    });
    expect(parseLaunchParams('?quality=toString&scale=0')).toMatchObject({
      quality: null,
      scale: null,
    });
  });

  it('reads integer seeds only', () => {
    expect(parseLaunchParams('?seed=42').seed).toBe(42);
    expect(parseLaunchParams('?seed=-7').seed).toBe(-7);
    expect(parseLaunchParams('?seed=4.2').seed).toBeNull();
    expect(parseLaunchParams('?seed=abc').seed).toBeNull();
    expect(parseLaunchParams('?seed=').seed).toBeNull();
    expect(parseLaunchParams('?seed=99999999999999999999').seed).toBeNull();
  });

  it('reads viewpoints as safe lower-case names', () => {
    expect(parseLaunchParams('?cam=Racks').cam).toBe('racks');
    expect(parseLaunchParams('?cam=../etc').cam).toBeNull();
    expect(parseLaunchParams('?cam=').cam).toBeNull();
  });

  it('reads autostart and noui', () => {
    const params = parseLaunchParams('?autostart&noui');
    expect(params.autostart).toBe(true);
    expect(params.showUi).toBe(false);
  });
});
