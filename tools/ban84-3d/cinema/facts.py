"""One source of truth for the example shown in all four cinema shots."""
from dataclasses import dataclass
from fractions import Fraction
import json
DEFAULT={"rooms":10,"days":30,"fixedVnd":105000000,"contributionVnd":500000,"illustrative":True}
@dataclass(frozen=True)
class Example:
    rooms:int=10
    days:int=30
    fixed:int=105_000_000
    contribution:int=500_000
    @property
    def capacity(self):return self.rooms*self.days
    @property
    def needed(self):return (self.fixed+self.contribution-1)//self.contribution
    @property
    def ratio(self):return Fraction(self.needed,self.capacity)
def load(path=None):
    d=json.loads(path.read_text(encoding='utf-8')) if path else DEFAULT
    if d.get('illustrative') is not True:raise ValueError('The cinema cut must use illustrative inputs')
    keys=('rooms','days','fixedVnd','contributionVnd')
    if any(type(d.get(k)) is not int or d[k]<=0 for k in keys):raise ValueError('Expected positive whole-number inputs')
    x=Example(*(d[k] for k in keys))
    if x.days!=30 or x.rooms>30 or x.fixed>999_000_000 or x.contribution>9_999_999:
        raise ValueError('The current 30-tile mise-en-scène requires 30 days and mobile-safe totals')
    return x
def vnd(x):return f'{x:,}'.replace(',','.')
def millions(x):return f'{x//1_000_000} triệu' if x%1_000_000==0 else vnd(x)+'đ'
def percent(x):
    return f'{float(x)*100:.1f}'.removesuffix('.0').replace('.',',')+'%'
