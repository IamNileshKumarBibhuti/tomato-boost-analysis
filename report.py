from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from pathlib import Path
import os
for f,s in [('R',''),('B','-Bold')]:
 fm.registerFont(TTFont(f,str(Path(os.getenv('FONT_DIR','/usr/share/fonts/truetype/dejavu'))/('DejaVuSans'+s+'.ttf'))))
c=Canvas('Boost-CFO.pdf',pagesize=(595,842),invariant=True)
c.setTitle('Tomato Boost | CFO decision memo')
ink='#142d33';red='#be3928';teal='#05796e';muted='#465d62';pale='#e6f3ef'
def box(x,y,w,h,col):
 c.setFillColor(HexColor(col));c.rect(x,842-y-h,w,h,fill=1,stroke=0)
def txt(x,y,t,size=10,f='R',col=ink):
 assert x+fm.stringWidth(t,f,size)<572,t
 c.setFillColor(HexColor(col));c.setFont(f,size);c.drawString(x,842-y,t)
def para(y,t,width=505,size=10.6):
 line=''
 for word in t.split():
  if fm.stringWidth(line+word,'R',size)>width:
   txt(42,y,line,size,'R',muted);y+=16;line=''
  line+=word+' '
 txt(42,y,line,size,'R',muted)
 return y
def page(n,head,sub):
 box(0,0,595,6,red);txt(42,42,'tomato   /   BOOST',13,'B',red);txt(374,41,'CFO MEMO     /     27 DEC 2026',10,'B')
 txt(42,92,head,24,'B');txt(42,118,sub,11,'R',muted)
 box(42,792,511,1,'#d6e1df');txt(42,812,'Tomato Ads v1   /   6 Apr – 4 Oct 2026   /   INR   /   IST',9,'R',muted);txt(515,812,f'0{n} / 02',9,'B')
def title(y,t):txt(42,y,t,14,'B')
def cards(items):
 box(42,143,511,80,pale)
 for i,(a,b) in enumerate(items):
  txt(56+i*169,180,a,20,'B',teal);txt(56+i*169,203,b,9,'B')
page(1,'Retire the 3× sales promise','Boost gets credit for orders that customers may have placed anyway.')
cards([('3.12×','All-market attributed'),('3.00×','Early cities attributed'),('0.48×','Early cities incremental')])
title(258,'What ₹1 of ad spend bought')
para(281,'Across nine cities, 411 restaurants paid ₹77.74 lakh for 804,876 clicks. A 24-hour last-click rule credits ₹2.43 crore of delivered item value to Boost. That is a measure of attribution. It does not tell us what customers would have bought without ads.')
txt(42,350,'Early rollout   /   GMV per ₹1 spent',10,'B')
for x in [-.5,0,1,2,3]:
 px=235+98*x;box(px,364,1,81,'#d6e1df');txt(px-6,462,str(x)+'×',8)
txt(42,388,'Attributed',10,'B');box(235,376,294,14,red)
txt(42,429,'Incremental',10,'B');box(235,417,47,14,teal);box(202,423,160,2,ink)
for x in [202,362]:box(x,418,2,12,ink)
txt(42,484,'Black line shows the approximate 95% interval for incremental ROAS, −0.33× to 1.30×.',9,'R',muted)
title(520,'What the launch timing tells us')
para(543,'Compare weeks 1–8 with weeks 9–16 in the four June launch cities, using five July cities as controls before their launch. All restaurants count, so orders shifting between local sellers do not inflate the city total. The estimate is 1,891 extra deliveries (95% interval −290 to 4,072) and ₹9.22 lakh of extra GMV on ₹19.06 lakh spent.')
para(626,'Pre-launch order slopes differed by 1.48 orders per city per week (p = 0.79). With only nine cities, the test has low power. City-level Welch intervals include zero. Rollout timing could still coincide with local demand shocks. These results apply to the first eight weeks only.')
title(701,'Pricing decision')
para(724,'Hold expansion at current prices. Test lower click bids in randomly assigned markets and keep a no-ad holdout. Scale only when incremental contribution after variable costs covers ad spend. A restaurant earning 30% contribution needs 3.33× incremental GMV to break even.')
c.showPage()
page(2,'Trace the dip to UPI checkout','Kolkata   /   Study week 21   /   24–30 August 2026')
cards([('−20.91%','Kolkata GMV change'),('₹3.96 lakh','Weekly GMV decline'),('+0.67%','India GMV change')])
title(260,'Conversion explains 85% of the fall')
para(283,'Delivered GMV fell from ₹18.95 lakh to ₹14.99 lakh. Replacing traffic, conversion and order value in that order gives the following breakdown. The order affects the allocation.')
for i,(a,b,d,e) in enumerate([('Sessions','19,664 → 19,382',27176,'−₹27,176'),('Orders per session','17.01% → 13.95%',335507,'−₹3,35,507'),('Order value','₹566.69 → ₹554.31',33493,'−₹33,493')]):
 y=343+i*34;txt(42,y,a,10,'B');txt(173,y,b,9.5);box(303,y-10,d/2250,11,red if i==1 else teal);txt(470,y,e,10,'B')
title(458,'One Android version stands out')
para(482,'On Android 7.4.0, 606 of 940 UPI attempts failed (64.47%). Other Android builds in Kolkata saw 9 failures in 583 UPI attempts (1.54%). Other payment methods on 7.4.0 saw 12 in 434 (2.76%). City conversion recovered to 16.98% in week 22, even as traffic fell again.')
title(562,'About ₹3.34 lakh of GMV was at risk')
para(585,'Applying the other Android builds’ failure rate implies 591 excess failures. Multiply by the average failed basket of ₹589 and a 96% delivery rate after payment to estimate 84% of the observed decline. This overlaps the conversion loss above. Retries and customer mix could reduce the actual loss.')
para(669,'Rain may explain some traffic weakness. It is less consistent with a spike confined to one payment method and build. Release and gateway logs are needed to establish the mechanism.')
title(727,'Action for payments and ads')
para(750,'Verify gateway errors and retry recovery. Pause affected campaigns during an outage. Alert when a city, build and payment method exceed 10% failures on 100+ weekly attempts.')
c.showPage();c.save()
