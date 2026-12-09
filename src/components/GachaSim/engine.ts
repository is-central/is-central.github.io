export interface Op { n: string; r: number; c: string; a: string; l: number; p: number }
export interface Banner {
  id: string;
  name: string;
  type: 'lt' | 'lim' | 'link';
  start: string;
  end: string;
  up6: string[];
  up5: string[];
  up4: string[];
  primary?: string[];
  series?: 'cel' | 'fes' | 'car';
  lpool?: string[];
}
export interface Data { banners: Banner[]; ops: Record<string, Op> }

export interface Pity { s6: number; s5: number }
export interface BannerState { pulls: number }
export interface Totals { pulls: number; spent: number; r6: number; r5: number; r4: number; r3: number }
export interface Save {
  balance: number;
  pity: Record<string, Pity>;
  banners: Record<string, BannerState>;
  owned: string[];
  totals: Totals;
}
export interface PullResult { id: string; r: number; bannerPull: number }

export const COST = 10;
export const BASE6 = 0.02;
export const BASE5 = 0.08;
export const BASE4 = 0.5;
export const BASE3 = 0.4;
export const SOFT_PITY_START = 50;
export const SOFT_PITY_STEP = 0.02;
export const UP6 = 0.5;
export const UP5 = 0.5;
export const UP4 = 0.2;
export const POINTS: Record<number, number> = { 6: 360, 5: 120, 4: 10, 3: 10 };
export const LIM_PRIMARY = 0.7;
export const LIM_SECONDARY_WEIGHT = 5;

export function points(totals: Totals): number {
  return totals.r6 * POINTS[6] + totals.r5 * POINTS[5] + totals.r4 * POINTS[4] + totals.r3 * POINTS[3];
}

export function newSave(balance = 100): Save {
  return {
    balance,
    pity: {},
    banners: {},
    owned: [],
    totals: { pulls: 0, spent: 0, r6: 0, r5: 0, r4: 0, r3: 0 },
  };
}

export function seriesKey(b: Banner): string {
  return b.type === 'lt' ? 'standard' : b.id;
}

export function rate6(sinceLast6: number): number {
  if (sinceLast6 < SOFT_PITY_START) return BASE6;
  return Math.min(1, BASE6 + SOFT_PITY_STEP * (sinceLast6 - SOFT_PITY_START + 1));
}

export function pityState(save: Save, b: Banner): Pity {
  return (save.pity[seriesKey(b)] ??= { s6: 0, s5: 0 });
}

export function bannerState(save: Save, b: Banner): BannerState {
  return (save.banners[b.id] ??= { pulls: 0 });
}

function pickUniform<T>(list: T[], rng: () => number): T {
  return list[Math.floor(rng() * list.length)];
}

export function offPool(data: Data, b: Banner, rarity: number): string[] {
  const exclude = new Set([...b.up6, ...b.up5, ...b.up4]);
  const out: string[] = [];
  for (const [id, o] of Object.entries(data.ops)) {
    if (o.r === rarity && o.p && !o.l && o.a <= b.start && !exclude.has(id)) out.push(id);
  }
  return out;
}

function limitedOff6(data: Data, b: Banner): { id: string; w: number }[] {
  const primary = new Set(b.primary ?? []);
  const list: { id: string; w: number }[] = [];
  for (const id of b.up6) if (!primary.has(id)) list.push({ id, w: LIM_SECONDARY_WEIGHT });
  for (const id of offPool(data, b, 6)) list.push({ id, w: 1 });
  for (const id of b.lpool ?? []) list.push({ id, w: 1 });
  return list;
}

function pickWeighted(list: { id: string; w: number }[], rng: () => number): string {
  const total = list.reduce((s, x) => s + x.w, 0);
  let t = rng() * total;
  for (const x of list) {
    t -= x.w;
    if (t < 0) return x.id;
  }
  return list[list.length - 1].id;
}

function pick(data: Data, b: Banner, rarity: number, rng: () => number): string {
  if (rarity === 6 && b.type === 'lim' && b.primary?.length) {
    if (rng() < LIM_PRIMARY) return pickUniform(b.primary, rng);
    return pickWeighted(limitedOff6(data, b), rng);
  }
  const ups = rarity === 6 ? b.up6 : rarity === 5 ? b.up5 : rarity === 4 ? b.up4 : [];
  const share = rarity === 6 ? UP6 : rarity === 5 ? UP5 : UP4;
  if (ups.length && rng() < share) return pickUniform(ups, rng);
  return pickUniform(offPool(data, b, rarity), rng);
}

export function pullOnce(data: Data, b: Banner, save: Save, rng: () => number = Math.random): PullResult {
  const pity = pityState(save, b);
  const bs = bannerState(save, b);
  bs.pulls += 1;

  const p6 = rate6(pity.s6);
  const rest = 1 - p6;
  const p5 = (BASE5 / (1 - BASE6)) * rest;
  const p4 = (BASE4 / (1 - BASE6)) * rest;

  const x = rng();
  let rarity = x < p6 ? 6 : x < p6 + p5 ? 5 : x < p6 + p5 + p4 ? 4 : 3;
  if (rarity < 5 && pity.s5 >= 9) rarity = 5;
  const id = pick(data, b, rarity, rng);

  if (rarity === 6) {
    pity.s6 = 0;
    pity.s5 = 0;
  } else if (rarity === 5) {
    pity.s6 += 1;
    pity.s5 = 0;
  } else {
    pity.s6 += 1;
    pity.s5 += 1;
  }

  save.totals.pulls += 1;
  save.totals[`r${rarity}` as 'r6' | 'r5' | 'r4' | 'r3'] += 1;
  return { id, r: rarity, bannerPull: bs.pulls };
}

export function baseOdds(data: Data, b: Banner): { id: string; rate: number }[] {
  const out: { id: string; rate: number }[] = [];
  if (b.type === 'lim' && b.primary?.length) {
    for (const id of b.primary) out.push({ id, rate: (BASE6 * LIM_PRIMARY) / b.primary.length });
    const off = limitedOff6(data, b);
    const total = off.reduce((s, x) => s + x.w, 0);
    for (const x of off) if (b.up6.includes(x.id)) out.push({ id: x.id, rate: (BASE6 * (1 - LIM_PRIMARY) * x.w) / total });
  } else {
    for (const id of b.up6) out.push({ id, rate: (BASE6 * UP6) / b.up6.length });
  }
  for (const id of b.up5) out.push({ id, rate: (BASE5 * UP5) / b.up5.length });
  for (const id of b.up4) out.push({ id, rate: (BASE4 * UP4) / b.up4.length });
  return out;
}
