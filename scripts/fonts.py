"""Regenerate the subset of Noto Serif SC used by headings."""
from pathlib import Path
import os,re
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT=Path(__file__).resolve().parents[1]
FONT=Path(os.getenv('ATLAS_FONTS',ROOT/'.cache/fonts'))/'NotoSerifSC.ttf'
# Only include the current edition's source text, even before rebuilding atlas.json.
sources=[*(p for p in ROOT.glob('data/*.json') if p.name!='atlas.json'),
         *ROOT.glob('assets/*.js'),*ROOT.glob('assets/*.svg'),
         *ROOT.glob('scripts/templates/*.html'),*ROOT.glob('scripts/*.py')]
text=''.join(file.read_text('utf8') for file in sources)
chars=sorted(set(re.findall(r'[\u3000-\u301f\u3400-\u9fff，？！、。]',text)))
face=TTFont(FONT,recalcTimestamp=False)
missing=set(map(ord,chars))-face.getBestCmap().keys()
if missing:raise ValueError(sorted(map(chr,missing)))
options=subset.Options()
options.name_IDs += [0,13,14]
options.layout_features=[]
options.hinting=False
sub=subset.Subsetter(options)
sub.populate(text=''.join(chars))
sub.subset(face)
instantiateVariableFont(face,{'wght':640},inplace=True)
face.flavor='woff2'
out=ROOT/'assets/fonts/song.woff2'
face.save(out)
print(len(chars),'glyphs',out.stat().st_size,'bytes')
