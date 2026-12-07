const { astro } = require('iztro');
const [,, solarDate, timeIndex, gender] = process.argv;

try {
  const astrolabe = astro.bySolar(solarDate, parseInt(timeIndex, 10), gender, true, 'zh-TW');
  const palaces = astrolabe.palaces.map(p => ({
    name: p.name,
    earthly_branch: p.earthlyBranch,
    heavenly_stem: p.heavenlyStem,
    is_body_palace: p.isBodyPalace,
    major_stars: p.majorStars.map(s => ({ name: s.name, brightness: s.brightness || '', mutagen: s.mutagen || '' })),
    minor_stars: p.minorStars.map(s => ({ name: s.name, mutagen: s.mutagen || '' }))
  }));

  console.log(JSON.stringify({
    center_info: {
      solar_date: solarDate,
      lunar_date: astrolabe.lunarDate,
      time: astrolabe.time,
      gender: gender,
      five_elements: astrolabe.fiveElementsClass,
      soul: astrolabe.soul,
      body: astrolabe.body
    },
    palaces: palaces
  }));
} catch (err) {
  console.error(JSON.stringify({ error: err.message }));
  process.exit(1);
}
