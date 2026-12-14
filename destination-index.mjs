// Join by destination code, never by label or sovereign territory.
// Keep the original profile IDs for saved trips and shard lookups.
const aviation = 'GLOBAL-AVIATION';
const labels = new Map([
  ['CG', 'Congo (Republic of the)'],
  ['CD', 'Congo (Democratic Republic of the)']
]);

export function buildDestinationIndex(profiles, scan, restrictions) {
  const codes = new Set(Object.keys(scan.destinations));
  if (codes.has(aviation)) throw Error('Global aviation is not a destination');
  const byCode = new Map();
  const ids = new Set();
  for (const profile of profiles) {
    if (!codes.has(profile.iso)) throw Error('Unmatched profile ' + profile.iso);
    if (!profile.id || ids.has(profile.id) || byCode.has(profile.iso)) {
      throw Error('Missing or duplicate profile identifier ' + profile.iso);
    }
    ids.add(profile.id);
    byCode.set(profile.iso, profile);
  }
  for (const source of [scan.notes, restrictions]) {
    for (const [code, notes] of Object.entries(source)) {
      if ((!codes.has(code) && code !== aviation) || !Array.isArray(notes)) {
        throw Error('Unmatched or invalid guidance ' + code);
      }
    }
  }
  const guidance = code => ({
    alerts: scan.notes[code] ?? [],
    restrictions: restrictions[code] ?? []
  });
  const destinations = Array.from(codes, code => {
    const research = scan.destinations[code];
    const profile = byCode.get(code) ?? null;
    if (!research.name || !code || code !== code.toUpperCase()) throw Error('Invalid destination ' + code);
    let name = labels.get(code) ?? profile?.country ?? research.name;
    if (code === 'SH') name += ' (ISO SH)';
    if (code === 'X-SHT') name += ' (combined research entry)';
    const aliases = [...new Set([profile?.country, research.name])].filter(n => n && n !== name);
    return {code, name, aliases, profile, research, ...guidance(code)};
  }).sort((a, b) => a.name.localeCompare(b.name, 'en') || a.code.localeCompare(b.code, 'en'));
  return {destinations, globalAviation: guidance(aviation)};
}
