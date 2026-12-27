#!/usr/bin/env python3
# PYTHON_ARGCOMPLETE_OK
# requires-python = ">=3.6"
# -*- coding: utf-8 -*-
"""
Gather disk and partition info for block devices (Linux and macOS).

Run embedded doctests::

    python -m doctest statblk.py -v
"""
import argparse
import functools
import os
import re
import shutil
import signal
import socket
import stat
import sys
import _thread
import time
import traceback
import types
from collections import defaultdict, namedtuple

try:
	import multiCMD  # type: ignore
	if tuple(int(x) for x in multiCMD.version.split('.')) < (1, 86):
		raise ImportError('multiCMD too old')
except Exception:
	import sys,types,base64,zlib   # noqa: E401
	multiCMD = types.ModuleType("multiCMD")
	sys.modules["multiCMD"] = multiCMD
	_SRC_B85=r'''
GhUEUl[%;VZ68pHI"hM$X1B4"#h#O6H9fA3/m22N/R.dJEo/8d*/XkFN%'oaOI"G&k1eYWlkB$[I?T)1I>R29fsp,Q!%GOkHfqoN6m.WDaN2HDaLHWfk
jc5d5/,*NO0dMdDfND#Ra8]_jO]=cEoj-uX(=1/8&OHM@^mtpBXl2KjJurNT2)`?.\G#oqmel&(e*+u3L`N!r-st`=7c6pLouN6X(]5gQG_7#)9n(QR7
0Q!V4usaRXK_$lW$-.MYqKQKV-d+5-1(GlnU'A(Q7C&PSHVdg_LLr#=#<\lRZ3kLSO3F3-s2D/EbXA@KC%@SofE9R4k8q7XBCSr6<o/qWdkue)*AS3_R
bal`?4E4K,L_5$JfLoe`:8k"gT4U@-XlE&ORhMs527<OAGab>iPGYH@qVRa9P,r%N$TXHp?#!n1h*]?#l$r3jXE)!hYe?X/U\C!eQqmB.NhG-VXRCpEO
@km*Z2C8d^r(ME?)2_Wm[q.p+_#lK>(oV^`Yl-#hD%as5T^,\>;3VGh<A!bQp#htG1K'+Y7i5L#-*A3ZYooi>RrS;G(k+j\;%#^i'&4l_:qtk=17[bfg
Ukq2k%Sg?D3]]o@4?ko$r;Fq?\#o(ICS*@8f<Z>gLEK3Ogtap;s7ta>R"k2'oAcI+3[k#$oR/]+<[OI]Il0b0S:s_f#oi+>Dk8'KEd3naq*VI3!#X=GI
$t6<q0>3gs4dAF@*f>@0+9mirphp'p@_M'B[\$cQhdXpb1j-;j`ro3<e-<dA581lr#rTi`OQ4p*9>Kqb\(6?>@/V@Aq@*>KE8bL5!1uQrqc+QH>rHGjL
F!;i7X;akO:-`Yq$*]kN+6lnEa$PhsTn;HfsSd+_3Z_qr/lLrVZ$FKQ4bTF-Veo)N495%\MXM*i>;Nq/JAGZ:9.^R_CsG4o.MI822&iB1_)9k!f7MVVp
Y#nEnKB_;Qj$aIAC&Y:C068g*Lfh[Y]sQi?FKS&A*0]mY0LFR\Q!,sa,dWG$VQLVnaT="PP2+\L:b]IhF&ZDBMO!)eAtHM#\PUXt9MKMR*mnaoV].aD\
i.p,nT_dWo((T=(70UBa;rre\AWg#lYdtZT)(I,VBcY(aV]?"$2bBt9P8t=4^1ch:"n'>Xnd]gIs(uqfJe[2=[)N^htHB4*4_FKI=d*YY0jfZ/iCV"Z&
;J?NYH@3CI(@UUaJ29F&4?<0_.b>J'%ARIds(ZL:H_2;(B:01(4*["b/KP2G"T1Di]hcZDBGE3LJ3rGBq5f'CR_LMrrg3GR>qDlK._+s]5O*uZem=A8[
2dIEZN(8@J;o4*%7,fg0A13-/9&c<k@-:QEo+N5!\Fr\lh,@b6^og[MO4h\.eBH3f,5-+D">d2q>&87EYS5O!o,AZmf']BjuAiT++f>=P4r9hGW>\)#5
98[]alG%J0l=6+0G0/I>H`Q<L9^8K[hh^Xd:h>&-br=5/M5a4We=OmEE3"Fl6Vi^_8nR/-+1^7B)94hYBji"a&FIlm"bcnV:Mj4\XY!na(7@)3jmPLPU
jB/%F5[.^bLT5KE01)q/i]D(`0614\HqK3Q-?))c]D[Y7r?!^;ZQ:]UV6lC@otJ]Capn:u*.G!QrG&V5L<!ZB1=d;Y6D@48YEa1e#!EAI6\Fhd>8q]m%
<8(cf<"uDQ>jfonJ]Ak5#2b0Aq\"Jf^6O;YpWcnL2O3kArq<H#rH8]@X_qXc!q%EE"q=<+jKA;'Mb_\80]I[A99C+$WCH9V40D&SM4P5_EoIi!q#U>k9
\k965$@W5idq5:$X"hH@aJ6cd;Ei1Ubi!$C+_W/1Rm*QpW%&RqrsgR&MgP^g3?)Nq(012_!9Q/EgITZ9rg3bd3.Ckt1q>E<j6Z-r33lmehVKKf;]C@2'
JL!;r%rnqV8tRbIQRhEi?h8P2oF209"hl$6[n(?n_jk`d9t#b/&.+A0K\,/co0f]E7LehU#`72%=ikr!:+iW%GXhuj',aE')Col,-N:\=[IF0"L-5(X/
%u,Y5h,lb!ae%5$r8ae2slt.5HES-:$:*;@:*EV9mWl)RGSS3C#>!9/a4/9c'j7kFLbd9bDuZ?9\EVQ4jk$dg7]p5q"2"'`ljaBg&47p'2M9^mPI-_tZ
.9VIL,sg*#kgRXSeb3/dpr5ZYUe"T6ItQ;@E&aY5E4$nl%fH@[>4pHkh:A9W56&Kjp!HRF2`i,n0HC04D_=6e/--%)%^Dn$NQfD%G%61m>5OhLo9ghD^
t3^`,#l8u)eEn=;S["HdC)!SfP\q$!clBVfe9l;DOTbIm2.FE#T1\hVW+P)(HaHjW3Pq%XIj#2LeK,pkY5$'I0kW=12I0(KFkK\05HC*iL8PN*Dn/GoV
caXA@R=P!(aSILs0Ni!?0@D#Hq3lm(@^:o=FM9Keg:DA@3o`(O_n\`6`SC"3)Uo]?1A(94eGD?%#7B3+;n6).l@e:>0O?KYe`Wd5Q40kq4lL'6?O`p?'
Fk!)9/=bM<BuU[9laS>43`"pS2l6';S'L/;Gn#8Ip%p+-bIg=_OCsbSr^SCY#NTX2kP>=<9cZ+G@@'2i*MHdEP".i)$-DeA?tNHrT+;W6+XIImK_TSqW
IO!Q)1e=BImcWmIlXe,rW/(Ysum5OU+.jR+b73f^kU-Y*oQDH3*3ZEI]]ETND:+"CYMe)0c;!rL`9KN3X-U`>GdK=aAub.@=$X$Rh,@qbX.M4W$ql!!?
?<e+p"o1T(bBj>,$g3*-gI2?(Q*n;BgJ5DUOPf_dt;o*g,hb?I)`_UH*;OGs'Z8-5&F<)nSd78ciJPseM=,SeCT-9Xq:$-,%&o/]gW*U6>V5C()f'Dfl
YfM7$JA6\(0'D^`XC-J?+S00sdjHgOV>D`9XiBdLL$IQa-S`,2=ruUYqF;gC[/[K.L/9!!q]?;MN2_#*3E"1P<$;Ei5Y7RMh:PPMB/0%!Q&kulG%WM05
l8f@?C5QK+ePdfB)Rs4.L2!T[87h;DDGiI02sV?uSk'3H4p2*t@"U<r,ES?fLR6<S9bXQR;=0^sSDNZ'>C/>])-pu68Yn(MjLGu@/ejRpa>LCPH]%g*L
`,jfVkJ<ooO<:>T)gAIU^E'l+l&W]Os(gt!rq92O0D"XnAX;;lDXq5D"M>,YCrb[[c1gcdlEp@J]+q-e=/0$S4FFC7jOIl\O81rZ$ecj)4f+E;%PW3(K
>?p"]U]J=q?S=!R<EX6lMhqLc"0nI#VZm1IWc`X5'/<HW]BnU_C@2DLp$"0SF=s7D]L!;Hjup&6Wbg!kW=p4a;F'Hud5`M2c?!X6a"1GSk"Yf`]ptYXh
pTRc9G[5i@N%&eII@<'&IHI.FNm%<b7ZRD8;^J;/"OT4KsQm.E_r*E%UqoJM7aq.^?if$/#4Q4%W=q(05%VF]i<`&ktqk3YjE,D4ugbUH@c.:C`W%fdQ
^6hC,2lVZCDmO;o$@l%scVTA&_\q>$5S$r/>YX^+&7Lko2IbF9BHPU6glk9(@)@p77Ak^NsH?W!NO-!bJ0-R'_([rUjUZ;k6Jg[s.(`G;F,Z7I_Qf_d#
cU%?I+r&XJ%$N6h;9GOJ^\",`6q#d_,<]h:,+_-Ofr.,kn45j/a.M94]##o+*\INE4%938(a[uKauC!L^<Q/UYp+d00"'O_11<Sq/d<`@c;hi\J@/WqF
V7G*i4&s,Edm7sjDY76TE-g.9Yh'#fGf^>4Me4V=CWCp7LUu9^jSli-)q5"PM+du%B=Y<Hr5T23nuKVHt8R30reufdLX5Ls4rnTMRXn*R?6l<6dokWdZ
&&c]>G.FB03rK-/](/A#d"rQ/Y^O*J`.CC\+(?AO<[L&3gSi):J_T;+u7L"5fI)_F@93l@pBa=dTVjp)g.UMUkG#SD*M&Q-YNrc9Q5K$h%"#`PuJ+CAk
Ls.iUZ+XghJIEQV+Y$cX)kY\1uM.i6ONHp/!5GQ5e.`[RnQAE(-#Xa-NXc>KKQE]8\PdihDF`%uZgUrgc!34:dC*J]9/?$s.QZ2"Cg+l<;`*W`#Y1*^V
;JdnR=\J1Rp(:QTnp4A&0IhXn3#g5.9j*3BcL1!I`KcTt[?rbtmonR-G^@D<3,Rgok=n2WCMQ7h5Sd;a6qht8:0bH6p)H;+PFp9C:1V1^umhFUTeG6pE
>I%4B;YZ$o)@.LAOZl`I-QcG<X:8U7R_-Y6D'4+':jV7sGNY0S`Dclp]d_7fZBg,e,Y+*4<q`766^VG89sQaIa>VTZVg(_-<)Y8$ANV88_VQNO15T!F?
%4'JP`#h`74DB-aF3Pi/m>=comMr=Ms1e6CSU,6NYZRN5[f9GM4a>D5E)+3biabNO&[IuW]rp(Zgi'\1VB)ep:4t[@LYdG4p\D!Egkb9\2SR<p"4R<8X
h;="qEYuNkagL_4Do#cLbRP:FKOG^RB,<.&eknjl`t(dLX'Yi1@`]^dg\VU>"h*kp6jG$fZ-\oHG\](<<D<4RE`F7rCYl1&N6nh-8OjkMtojjAC;R<nC
'&]#j%@,%#cfR2F/752EsM]h/ZLb*iL67-(*i7fd9.YQ114AU^S\]2Th8f1Au+l+4C1ps?Uq4?AK.20:H[,VMs?ClZG]SDjEBCh&S3nID]>Kt%:e+G+C
#.S?Imi[Z1?,qUrN1PA\9-GX":kO7r"o@62^ftI!\8(V8.9Q*[!='roBpTZ*AN!am3\XMmCN[hRM@j#K>a'q>&JMA_J7E3pe^nV"RS)_nX7_o)4eu2uL
YLYF"rsV62@1&lER6ZL_rZ=TbF)ZG2W^R^ILQg_O@QK[sd6>&@*8mVRaZi2#YVC>geY8]:$@/(D3$KSNV"XZ'NsjHmTkbC+[g"jr)b75e3_mpT;C"hhe
udDB6`:GGMQ(cAW:eK'IZlkMUlIC=i[0%f_RC'3MuG@nkp+Q&UcE0X^]m@$k;+#4:6fRbD5`^3^I0)ZaOUqp7qs>KaW(AiW`[:,X=/gi(8\"UlT]+#VT
;R.)T/-&1TggFH5H2CD.7&&%X^gE%:(+<"$X-.SrVl#Y.X:.2KW>WNAe&e-@Pg)4\&0.<n#9sfqi]?egMhQ"&Z[_:lO(p)DRC=g5rg!k6+;,9h/6L*rb
-^bW]-1WB4(P>4<M4h&0Gp.lL^f;@(53;5,=g"ho]CLd^bHJZr/jj^ijj7[[-f4UljBcJN3>fD.a$C'X@`N+MQu17/KIjn0TT%bTR#,7(5C^;j"^qIq#
m*WPR'9DWCh/26%@/C8Dn2cYNAME-2mY^Hl'r-7ko$*%u=8.EOSdqr(7R*C7[/#Htdg8Cn73N%r1c/J71LMtW@o_.LmCr!,Kl+]E-q==%")aEV@+7$Z>
r:W!s;mLIPKbVi[^diVu%5(Y"0qV3h-+0\'66R@j<a;S_AUpPN1dHaf3"<Y[f0CUea.r)JW16%b!J[D#pJ*(N;W5Vt'(AqC&8+D[X4!qt$N!lAX<eCun
G%#W8>GN7]GA$5\;`0j3h]l@Pjc*TYiAV_'*j4a*u.,f(PP4RRJ4XA:G*TOWWBiG@,sAGq),fi%mQl@+Ui[1V'O/n3X8XXo@_(6/To5%e1)&-!TL2^<'
49X>l#)P4L*]BWi"HTd)59rDHEEOq<4PPM;.iBS:,A"o!.;%EB>*[I`PpC!G8`7#%VqNMmn>V`>'?mPBOR?"VMii*i->CGD*iKO?0a2(K]:3WmYU"P*a
RD3bN$-88FP[8mrucog^3!F2[DJFt]t1`DK7*@32)r0hl7X1T*Al4G1bR.P7:pGk"K=k2`JM,@+J;orRJ%Xgdof0/si<oN*'T&>\r"E\Lbo7h0hJ?2?'
s!64M8%m\:Q9gm>.#luBiiT.Zo+U=NLf9i'&o>o4Rjok7T7mDTBD12RkeL\&1%FiUI[)83ZrZFKp*g53ECau/Wgk)?'6Jl1qhVEqo5_:!(=7mW5#K>Y<
3E<u6cdpe3gMA&h8iuD.]'m"j_<^`_A9I(B*>k?(m93'+MRKco<._39qoC;tV(e_%iL?dIT/jmH7**?WI:rD3BnG;f2SMO>,PdlrGXtbXIV3.RUbf%.)
77-h\*5R]X'-@V``^SidQgYi;-I2LC*^;=Db9E<KgqVt$Y>r]Q8mo_PKAuI3[bTfqN554)O*UEh"`suqtrMeJKpF_cQ4Q9,EHA1',HjAfI*VJaYFta"a
S,AGU.eZ_0X^:3kT3@kLTJPn6IJu?ohY-9*-o:r7p`Li;^/-a)lipFR12XE<IG4mdWK#Ud:Rl;P@6<?$ej(CR#4&HY$+JH=T<`)"V,cNAmi6.'t8DOs_
$4W+.:=;q\+Tp]BCNXopC,'O,MY^@-CI51:7Fjc"?']I9dYGF2"'Vau_:=m*jU!L)Q-3X,$n@3V?Ale50;_9%?`Hqr;2f'mhm;M$*^Lo:AT[@2?($:;?
Dp2&F]%UoVaas.%#6Ik_(ba:+_Zu65J06:MU'<UYp_-lS8(hQX)7b&;V.b<ES,d?)^T[=LngJQWEdZ/[DY[cQj0m2_P%](A"'K"'F$V1RL`;UB?k`;I[
r5-$NoV`J:$j`+r'oP!Bc:,Z?kXs18I"Ui@:^++_FL7k@^u*@9:0"Df'/?U\62sXO4mJ]:pOlW-1ghBnA65RU/13^aTA8"BGM2q4PZd&0g23Z:^"B=#f
P*uQr79'io%McIpspJ#lmYPXZ#J45$dET7mqqO[ps+4:5,fP;T6V6l-e,u-?fDpe)mbFsa=JM]!k3s"Ll:o+0pAXOp'P.$g/NC:8"[TRn(hc(.%p%e;&
g#*YS6`m2`#'`D5LSM!D8SO7Q,u<M3"gW3@gA?*R7GGP#D>_bjZgH6\$P0'I[hTK_#d`,o6[:E%:_6+l?H$dH7SW#>Tuq_i27jl(o,`,1R+JQc8*.-CR
'=_\6b:I]6q%X6P6"<G-i:Cma\Q)c!\Jf]AUAH;b<5$ne`d5f1U9Td%#+0]o<$Z0D#eFm-s>[-#CdoD9Q^s%c1R&(pc;FZphp;D/*b5-3dAA=\YbRIt!
DqJXY4\sqt..\45&jH7IIee;KT#sCI<k0iO-W6^8jdmr`c'"&ma0gA:A4X@6oDa;X,q=MA5#4si0"iHp0E7Gib,s^JFF7o_%0Ss`o2V./Y^4)8ijLt1S
*7<8hoSiqU5*VsT2sUU9NVEP!i1;-6g!\Z.hq!rZ+hW%1;W>rjh4DkY.YSB[mO@O#!>TG5;+Kgf%F2a?da/Fj\`pnHbe<8F-HoA1e*YiG)qJ=JBau4dA
d!<[,K57h3E0r0="hMK*jf[Z>=34,VRCl]XLh,pm.RM_.Wg'Q@OVbaX>RXrDp;6]OU^<.eP]CebMD$W%V"6>Y`ko#K>+5ti@H.DI&lV(cGoZ%D;V]2Ls
BnqQ`!,KOqC,%jBIbSd`ZaUV1u(&mncGC<"rJ5U.>DTT1:h-XbjPR45,:tX2JN8pp%u[3\a5Z[m:TqLl-93[PaR!.q:.\gSe`3SXuefOYi[7("L-=1ci
eX5\\=-BIiamdSiPR1abHNCfafiA!;6>&H[3[Al+K2`j:o-apW8u%7b`elE-f*=IDOhB>j+ceqGWH*g%-\S%H'EKuG&nZS%TnenCkn32Pq896Tjk[5$3
G]n2*XIn5cF046Wu,SdjlL&aK#'Jg=4ejm>JY4>5b+&<Q8eN0d)ea(0kG:?O/fp&Y6'j+TOPZKC6rNhhWV.\a7e?-@7F,]ZD)cqq9HF*:A+_tRXH^Jr'
`\t(:I7.,rQAjEI`Zq?[@[!0)lF2WVW^bhuS,qjkg9qUT+kA/ig.O%B^F`o7C[94B'Bght0pgJDmJlbiW</.7DAX>@9pD9q;7_9IK+0_n>)/=F1YMsmY
"E\m(7PnD\Cte"j%j`EWH:_=O^p!YNPYeQHc<T:23;9Nl_o\O<%heaG9^sf+i4iRj?B=JR#%^S@oo\RVJ<c`b`^LLB0]FAomK;>@K]<h;K*(\N2rhGkH
e*uqMrm7];U,:H(r_2?mUdfr,>8/cS9/:eR_++BQm8lefN[W_jP7&?&?dZP_Gcb_kj3-N72]nLt0dd3n:T@p?JmkV<9[0e^Bp[Qp+uI'S5=O2tY;B[&G
O[GXSZ7fMthtD@Nl^Me2N%35lT?9&Ks5^Y($a,_e\fMl#H(l-?2Z$`+e4)#&K)$c84.rdHeDFU-=M4Z?p!%mrEX)9CZBm'F9u^/ArK)l@N5+&ih,+Q`/
N:j@RuVMdPU_%)?PV013ILY%4YU5t0O:X6$Y=6%@m[%o*o8.`VD.VjecaZchPHGb.S01b%FTB(*L:G):jf0N:85C_r.<&`O*@tu\,@R!1t,W2pGB\?>^
Jj#W=H0hionr\dG*3:<A>%oGMV$.7W2WDuu;u'7_[E?Uu*D5AVQunhe[]M:lY)gC<p9<-%D"'`%C7+TE^l3Y<Z0_VR0a[AZ3)8*3B#]g`&O)qpTB:SM]
6APU\V%!Xj87XNT0?-a+0f4[)\2#R4q2O?o`GR>a&d:Q26KM>^#o0_6Y?Ao%gO`tJ(/3UII/A^T+=Pb1\LI@^-Q;+5]q^=>ug:N08aO7[+<oqf2_NqI<
uPLO>!O;LkCc?$T*W;3f]u(4NLB\?tdIBibF:l=F!2dBT7DVFKe8l4IYX-Utkcq5j_"?K,#.dq"MDZVMU2Ahs.bhk7S1/PA8[2[D9t32j=EXjlne!P^u
X@LM6>mESj^XhIG_.V`b8(-l3[F6\L"XJ7s1H9HF6oQG]joe2Bf#_Er=KA:G_YRU7c%:e@>$0%#4anWo)YO`]4gjI.s5!(W"r\2LQD@o=>?p=/e)=dA@
:.F\s13gJp/:\jn_aiQX^i-HDLc1=e%*<=FfR7fNgj`1jd3F-f:O,ET6og_#f'Cs7666J^@8;d2-%r2$DPYi[^7s5_sg%[E+*XK)>c_1pQ7Wjf69>o7c
--C;D$3?;P'hCkVk!EJI5k.3TAtfKE!%>5`>V0D/Xn[RBd9[pLMrf?!*g+DZf*StIi_<='7ZI'%o@(&<pEslcS0m(#;#j#OLhq;Vn;jm61Dcgp[PEc%1
k5*Lb8*ZPA!!+>%#+AMf']Q@4%ei83)\b,NNOkuPUCm\7p.D<ld_g(^!HBP78dXM?n3d,%tk3tDj<$)ku5f9-3XW@$[Gh5>Z,As(J"Z3_oK(N^889QA\
aG4Q'SFk(mf!g'%&I6FGm/0@g?ijd\/X/;V)'g[jsEu/l<FpLV.`C>%tZ?Of=]./sn]2>0l%ON!+"9Mf/%O2rB#UX_k9$q"dmDT<,-`HP2g;GpS&B,G\
AaG93LG:9&]_ZcX3Me>]'X4G/co*s.WQOpZ#jk"DThqbp,p4gij<WF8g6Q'7i2U_^Wll%n[KR'3ZuAOIRtOS3BY7BGCtL)#3_c3r-!OpYmQ;m[jXgND9
f;>pq[VVq'45b@7MVNhe$DaVo0h^NWHh,r%(aTYpT"3%#Jc4toAGA=/M)Ot?E$sIDW6&h]qOU]IMDP=FY-oEZXAihB>FuU?IV(Q/A8nDg7]2fqkfGIRl
FB=MZFP9H9"eZ`=64n$#UC[O"TAW6-`[n_FCNB\?DR9gloW3faBM7!A0$BlRnei<TWIU?eao/#f1<.TQp$IV4^tYW1e#RRKIaT[i-1=$`*_jmlA17+-;
(AFC??BGC#7W/s:ZI<L^jR"Z#*o#DR4TRJV,V#LPj+Pu_e".l/*CY<TBh&OSC+QISOH#-l;&G27BAaIV62KZ>J]5UU]tFFPd(*/&S*)-61#PW4RU][4&
[nnLO>YT8c!7gY3'beHj/7RZcM@g-G<ODQWG]ijU.CK%c&^>8c/B*m8LqK#Ku<d]$PY&kc).!r#,:HpAVi)bMI8XDnk!)k54W@0'T@irHdo6Skqj=0s*
ZggAU`SqqleM]6"\#VmHg^N>#!XWZ<7+fufG!i_,XpdZG'q5rRO"L6)):PSoBIqG4*9Vf'&T(_*BGi[-iIO$2c1ZJ;4&dA?bIn?7X(9_KiO-g<nA%63V
&#4Ug[i/+8'0N&4DjTK:$H(:hKYbheYG0s<]Zo\l(PThMMc1u0_Cbp68$/f"Y.L0?2C?!b#>jYr9>0AV2<6pn>FJ59Z_Fj.CH*T3d*]cT*!`WjUW_gB*
NU#WBfL'<`U%Vit$k5`ejg(%i+Vsf;I8Y/=*MD*d52^Z=Vt5i*e5O)YHh+=F;en0-<@E%H;JQk=:-q&u(n)8'&'roi+8aH-G^V:f`n_2CBKE!<JiUD"o
9i1E>i&ZhZ/cmo3[@mn1Cjj_ap*$K*`+"QgWM6_EtfG+Br'R&qdH\X[+Mg^3r'`ca"^W'_dV>7UaL*,dZYd%(PemnDiS.rS\-s_9]N/qO'WksnoB[BHp
E64J9bH2=d5SeTH1'h3e12BFjh_hSKP\PW83775HR,CD7FHa[$0VL0A0%rU?%4]+R>dQi&-i)=ui6\Bm#]6%@ZCD\B[?j4VN``@[Tp5"#7>.VI.@G1&<
44Fq!s$CQU3E.qm=qU2PXg;I56b>AP^VFHhOc1>=OaO!Q$lSmZ0=I\AJerI!27Dga)qJ1Ao+rd"lbg'K?0"'$U"YV-%M<Z<#di<YY>MP?Rg]&R6r/qu<
k!54;K"a@m/Dqeq17Qs`<>g#Sub"!r4J8?NA`&K4)8+0osbRt^RT]6#B:N=3U&M5T6KFn@po$O09e.kX_qqZhh#,CHA=lJqniUL'(SP\a<m15loAZJ=A
Q].Ib8]M^3WJ#0A!)X3L)PrA3k/3_R^rE_:rXVL`abZKV?K\t(#"J=U=r4a9/YL+OokSYu=J1k+D1&qJdg-=>iE51"$CCaeZh2oIZLGU[Xo0XU\Na6YE
14&^jO!S3.cV`#<0_]RUdk0\7\b*N+,$ERQjl[#)I"l6.5Tsp;F/_P/P?fR\Yjk^>*FqfL%;1S:lA<;P<3>h-JcEE43b\hfZ7]8l`Z__fU_Ya/:*5p[I
l;U(c4@.-T*O3_cY/=)r?m\reFAmX*`8g"`pNR;R4Ft&5mE]3&U!JrDUnFo,'RkV)MJn<P#t"0I[mokY(m)7De3MBr[r[Uo?][eO?%W@Bd=VY:e8F&l>
MiTj,t=BV%g=O;'?EY9<-f.t"q'GB,K@8!8)/5mU.P*LJkN%Hg2r(P8mGK37r(F6eMN(f]2+2:0CiI35Y%rIOKfKRsk%*G=hRlflo[>2<#NS!'>UPJ[F
WFJk,W6t3+$W@AqU02Q-=%jLsIr1H8NVHOYm![m=ZMNDcS-u!g6A.RlP3`4As.8.BuMml`:SXo2\)fc[;LI93sIVb#,`Sp9GhnFIUWR8`.7ufQ;O/6DC
91:`2qhD4k*cok[?R5]^N4M#T$)jFU;l5G?cVW!$(uok[Ii'PtAh#3Z&OC,LO"1X,:YOL;dnmGPp=9Y(CJO+\"Zk-FrnlGP7mJ"o(j/,Yl17$Ub3lE.D
AC**d(?N=O\V?g)I71`n"TQX#Q7tc-3l[C'7f_*6`Qs$Cq(mrjsu?g^8MkRLMftcZkh<=Wj"N$DCETb$q?+RU6a'MNaB/Q-U`4hNYm]E9r"LCG377nMB
QPo%?Y8(5VjBl`f;#.n]hG$F)Q&7`5:8S6S3)_joX^/l'HW-^NJVTT2YYDnfp5*:dj?"n/`X2RWdGq3n7@-H?ANbR\[TMNR/CS+@bo%l8:J:Y@VnmV.q
2=71Y;Y"BGtqk+s0>Rtrn8ddY8W]pUuB!N1]cYF_Bc&ufl*[SsS2KR_^6S8OoM`jt4WBFO?8LEl.GW8qm8\C"+j)B8?E/>%X!,C(<FUV+,e0$Ch-2J3Y
OpQ\VhKlCg+`=tWBArLO=4F"*U1.$abMqdf!%ule&H(1#pL:Mc>:U9E%L=TPX-IMW?X-V7gnn,VS%ErbPJ<PD.(mEdfGPB58HbRU''I=c*TlCS=$)!;o
nfkpX?/OB-Rs&rClrm#0<L)4!KAb[D<P^loE2ObU:(;B>O`IacE4FBG7nn^3hAnrKITQH!eAW&VfYV@;UCZq\qJr!4]Wl9hl`k^RmV&K:3o?8")K?NPm
<!%l8ijg5(j07_>pgbC,UZ/Z'$EoOVY&R17I.!?dmmi-`_TqQNm)541i\_?Oajhk"%Zi-=BE9;jkb7?_,60_nB&P7Wj1HaL:Kd(Z9$8:E1qCDg^p`^,G
_3*p@c9"k3K4cqW>D.]>*`^qqZJRm<?=mdTS1dg&7Q>?[^hdn(fSaHZthGho5QeDT&-b3nM*W#N'8d`QMB:bo&pYc2N"<)B2B7P4'Wm.;FF%/Ws[7a![
ZKp-s>KeF%aPjB^n5;lhZ@IJaK.$`&]nD!$tDShm>k[m=S<KiVd'>>dP!hCh2L+;qb1N0L+DVOS,Lo5U2'V9^j$GPQ?l\.!JqSl&K(MY`c#Q'_+<]Cj#
J+L&2Gf9CqoP2L8g>uW^:Y(Csq9Tdc>2\9fX4h#(0g16sr0HJVSbm:c-<S(*got@W-+9em1+`Bd/.?"=_p1(eXlD$;`coY@Ae*26Y('Gbb1I*Z6MWX`8
,JXbSqnQ=I!PV/u@-^q;IG?TiQCqA"D(HU"Tck:hU($Oa:a/\2Hi&rN*ORso!3"%LRUllP+ioUsfdV#f4u8i`WO-?3Uh,?]!2<?I\ej5/S2P&+:n;K+U
m1dRNipDOLLLSMP5e,f0G+&P42hN^McjFG6\gq?S`t8[R&LCH/%EK9P.r!MI-F_LS,%lp6&8i#B60,#5V/06AJO#$ZP^S9%6[U/;8FSPTN%?3VEhhK%K
";8J88G7\E>4Y8^gJQcrdnkTPl?F<m:&P+K>Hb$W&ce?$I?V@p:UpFi3j(+mc]t..q"q-T7`;\/@i&h*C;42mt::1<I#'(f*#$Bsg%Yn8i?M_X&;WGnp
$2Im5nQ``NFfY`KfL4BKah3D0-KlPo_QXNh#b25hCEY'nJ1E%Mr<2I4jEbO]=0W/:E4H,Cq!/!-j6o1RI3F]Xr)HX%;[OACTl?t&kPDq"9#B?]C7W-`G
O40\;DS6k!V"&?m`SdKpK3`_%?H%XA"<9V8`j%ZYU83KpLOd2P7laBeNdaOm*NQ.IQ#M1,lc,RSS==^eK,8JMD:=FTOXi]+G\>")4*hlgR[AYGg7MX;D
HHIajce04K:7#f&o%VM[)&BQQ[lflO`Hhs8[G+*k9\+*-)^B/9f^ie$!U^Zf'q;al(E-jMW=X\g9R"D2B"k1%5Dn\[Fk)mY51.rG%XA.WU9VU$<$nXu$
`+Zt<[(M2#JgF`.ES1eNLe5;W#-u/Te/@2Cd%1\e>8,B[2+NeBFDr0k`'N.g;TtmVWXm.S$&o%Ee\hq.88c1X;9u0S7::/SqD-$i7PAt8u8K.1+>[Q;P
e&+0hFUDTK,eDT-(a#WR>t?diNsXD(Vk,gSf(b!.[FkEP;NMCgOKlW<"_U)!-P6(s+[tKFOXUFsC6H@\l]I*Q8:8<4=[oPGZ)t?`]AmWM5Pe'%3tt%CE
NCD+.4PTC"GhfVr^EESGP1f?3oF7C5d^>eQ=fNiLR]MG0Rt]@qX,26e0KQaAYV<>UR9?JTqZA>#<$^`X%KAr&J4F6'G2,SoU!\+%;H-m^.q`$)tdZK6E
U&KTJmGMO)Jo[cIKSuA"dhe/mFJJBbQ6/r0a`M"TJh<8moI&0EG1pIc.C/`6I>`r',PU]!\cAL")?``D5,+U9k/ElAWGoa`S<op<kGGGbCF(8CE^[3`u
W]WcG^kCHt-.*SqGf+X`r!.H!IH\oJY%@6>PZVVUo'=8B\ah)BfkQBGh">=qdJ76XoPiV%M7g5t,HY4(P8s/VIWt;9jM.WU-\-)I4]A)Z9;m0kB*Y?\O
&(3H;$D3J0jS/4MJ,#b.2#gSI(l#GW,*H,rHNh=UCOa(q.MW;f627VE;KI,j3p4as4[qRVrI^bs*Ug\Prf(^V54_bg@'\l-gHA-U2WVW@A@uJ-KXUPkO
aPm#JZf,pg_as>+P+SM<X!h$PZ?X<Vkt+cef]hhf_%AiU$&VddF\Q[:++t?=jdUn]iMG8-dfT@u>AaJcQjHq@7cmg\$>a<OqWB!(AgOeAAC$LX4u1cSA
bdq?o$K.3A-Q?(u*l?G6/.+Jq-*ZV0,3DO8%cZ[/kLpaqc)5OtRZ97=[e4Ei/h34fX<CNeX#rFinCr:Y88G/WeChc@$LlijRc/[;TH6a02J+f>?2agF6
7X(%7^<#TISdqLUWc7D343[Mb;@ZdD_$%6h!/aR'4&E?dmOkb<83sBf`!Acme4;$7e%lbi;3pN*/;UdNp%_9gIop2el/FrIk`@OmUVcP<7\]?CYZfG`t
Y0*[:A8NYG4])'!r<XpVFjA8U^u=m$IT()Rdg!'6j5)t2lNPkTi1sBRjf;=Yj#f][-QOf/fo#*+gV$2>Xog86Ko$QcU'1gG!TD"g/^pi"!jnjsQ&<S]3
!$]90jhCe9T_k<dZ^+LXeeFj>LfP:-2S-3b&3+-MM"a-<@0"A9tFcp8HQ,Q?Z0V,S[.c'%s;)OPHPo8muQAfNiL%*clSh3AP))Ik28.<X\hu*V_TDFcm
Xf;</.4L%HY[=>HZG?>+1uW[]-.7]7a`,ibIW*ki*"hfrGDeR%Qu)`)(_?U2d:<g(DZ@B;fj\A#p11)1U\+6'Z8%ctZsbeU.jS_X*Ta0\j3rfZ<<]q]'
J['g'P-$_+gEA@`g9bIQcIaqb;pdJ`2b3]\,[D[1Z,W+=IHP0$id^ro^[`uHm@En<\J=(s@c=t\LOjB#ih]X+-Y0t8KB$[S/08S`%'7Gn^d2[S$enXVc
!V&kqE1FphV8\#EZS#tUS(9#NiG"J13$0si^qS:r+an%<VQs1qVQ6VM,%uQtFb7]gP<OH#)oM'C3*L5K<5'%Cc$F??^.iPAi%F![]=7,i7R9$=JYE5_]
^`@JmdZh%b-+4DPX%6\S8CmK2iFW@-MM?lsmhXL:T_10>]HHpqH9TtPg>\Aje>N`/MT[-WjmR=RS`XJWHmTZ6FPTsW/?%haBNM:BffIE3mWS>FX/jrEW
UR-K?G^A>LEaq`1(;>%VLgp4-Dhb>^9(@+d&dMeC38CA!^&Ml661;44F,3p_2*[$7c$_3&+Pi%\Lc61Ejk=CnFRcjnt(ch>;Wr(>*^f8UP_a>`a+lG'I
](ID=XS=1DtBnU\RWJ.%S`WcA3/"G[K3V@+h%)h]#8C72Y%=g>+>%$DAj7mM6Um4Zd+)q_KLpbdrCT+=&VPN6)j#X*;rJ)iDfi4ooWtUS@J'a0KpL#Z:
0X_!XhebDIinIUT:dG,7Mr+.NIljDI%3+>_!m@8/9;R(/%72ps!#SJscaBI_.h%icAM!)u-6BJcMH5ip[Z*D4p,+`g3/;3:?b$4ctEFdgE_<[e5[%i5T
fDd,iMRL>i/-/uqL>OSk%G2lH`;@7VA@>ue!gK)<:TcI13r%A27+d-U:n2pt.&]l]ZD2j(!b):&,g%uK>I#)P\<-#)jGZNT(WHc3p6\hNBNtQrN,(kJ>
\U\M7;0_q`\@R!S^WXL"Il(&b(1/KV3QMWfluq=pH"b[RWQ:lFYOB0j2:0q_=C`gd\t_6Id^b#l7ne9j;/\S*$</&:mj!GWh$U0I*jekOR7Pg(>ohhtE
;'91c*n]3Bm;@I^G7TZa.4:_=$o3P$S$m<PZM+;:@O=eGaY[QQ;h1Xf2>9_bY6LaBi1'Bs!L5<Ec]gM=7R@cI(9[5,YaVaXJ4bJ-nDc:(QN7Q&b#(N+9
d/)CK=DR<3K:0%qj(G^;Uj*[EB.f5Z+4ISE"AJE)lkVq6!"Sm#$daWjTD-DWP;u!fqYT9X#+*&HrCCGL5ITrEk[N0<BFg;`o5AUI"%)(*+)_bbE-m<-M
i]CV/0CM?I_/oZoaD3p<h@?5%VP40'nR#XF>j2D@kd1[&sFG+8'jTU&*kHe"o%5[NT%biBC4,nA9o,YU)HQWaX+c+s&Tjhos`OYE/k4?LW%51,"Yau0c
!fBuqhVf^C2r:ZsG\f*2V,?T'"`kpA)8$,6Q;DQ9V"dZW\_Gs&I4'!kh3c5G:btR:JoN\PZ0$q<O91qYik;!Eq92m6X,JZAd!"Ca'C:l<!ANPT?&aA:E
.=-`^/;&gCT8lj$ipMU])""XTXBUn"C9oD7E@$4memjOL+1B\T!tK"cFHk-pNc'UA-IjYJ4Tou:DWiaDB(3%,Y#9AQcRo!%>`H_M0Uk6V79QL`Ptgh!o
Z/WF5nIG%%GPYN]Z\s,mFH#jY48m>;,gS:SO>>n$TYplRZ%o-2H7j$5COa%gDUB_B]-$/VpqKFT?LKn(c&g;X_GC0mga,conMk..On!qble#XJjnjV]B
)+bgNmu^TdEY3M%'dYYc$0Ok&/-DPq>P5]im^b3rDi,:=)GYp3ofW>Pegd,l?>sY^3*[6S8p^Hak&B8;72LK7!""(U@"+l$i`+<H-=^)n_IVkHi5CP8&
o>c;'<q<m*S!.*cnLk/hk31&'l)<aXf12J=Ch$<j+4IQ/Bi_s56Z]tiRcF)klQX&008(Q7O[Z1SEn(`%qq`.0,C)mmSbBoG-cF[AAEdlK*bg$=tBOc!S
0ZFV8]Vef01qdr0%82t%#6]4TO#G&H'(uoFirTZcHTWr4OUh]d-Q%K3G9&'U3`6M!H\lmJN05Z*BH.aNMd:.?g=cTa?L5!S19sb40<3j#Cmn1L7[AE$l
Y%9[PWnq>]m;arMc'th6D&uO*Y5f8O2[J%=_EbKt?9eJSn4ho'L+>Lbl0'\+hF"QaICQW5;%\C!ca)2-kC_Liqc8GTocn@_=8o5sV/eD7R'(Zieschqd
pOGs''Qppp6T%r>,FTGDF::c)_0PNiju?pX$J0j*4d$poQkP*Gl%$R=k349`sh.F>&A51'uie<$\(t?9"G_AlA!f!FhM&SI?-"\WnOBP$h@8QQDA"YGR
AKY/n,[b#6Y3O>@b:.ADq]0Dh$3QCq#8'Ohl%!8K^b;[QC&YW#PG,rLB\1<.ojp8iB_Ze\X(9;P8R"<-=UtBI#G6Qoia:]s8<?b=Whs5T*J8=44J^7I5
2uDq-4FFZh3aGFVAg^eZp[Iki(<LIB0=T2OhHm=0+1a>1or+tQ!W=^P^m]:`ADTu#ItQ`)r,[2^`,Lt8lD50"Tg#@uKFG#X,W,pY@]8IqC7+.n@,ZfMm
c2.hrdOLaX=;>BjhSC.\^?"F.<NhAK/1.EK8f`=m.^(*b(KFC!1R[=kN/kmN5.;F"0YsDUWi1$genlIUAo#ubGFPI^Me81B;*@%AC1:40[4bt)1H?K63
::NOUb/8%/g:'MQ7C9e68=e]"H3(A+*8e5effo+k?^4)TJ'\koCMPDmLNMsAX&Wo!;p"nQp:9&uKTY@.P4R:oDJC:?ijd/i)<VdrDuDT?dGM@$+#-g)I
/<&2(TkQiHBQ8oYjrH9`ZO8_dZb2OT`4N!k5hRW*Wm@AMDofg/?Y2$b'VesIH.!%I^4q_HR,l.([3U:S&@5<*f.:[G005,.OC7$0n7$[?Cc4XDpq/E`g
]C;T14TZhB$LCFS3X!!rnpN`.Qcb#)gqPL<E7\+?#8$UQ(kdAW>D*1$>h6,fPY8XFHXp!p5,o9YY2k2]Ra`oD^+D./cGS!u;A'9<<ML<\KhTfT9MrT-Y
#I#B$eHg-4UU$XGDIrY?F<ed=QJB.F/fY/_:CW_].s4XG<n$6U,IOJ/#W6(7qHe81=QaZ3b:^A1[9NEs`*#al&F'WnT2mZepGeZ7?Qoh)dr2M9OYoCAm
4SNWi*DSr<bC!^/sQg`"I,Z,.]'f"ohLBQ>u.!$9X^j,0QWpiqGH7n-C?0m;H^Yp`E/g4^n*NW;Qqd0_FWO]sS"t#JOXHBO*ppH[=MJS,iH%AZMT5h2u
oQdGVZcLZ+[6lBG+gpgQhm.jqfMRJ8<m.Idi/P&XOGRcnH&$q'Qe?1sl^bmL5gs^a^gDMf<dFL>X"+n26sONs(sup2#&:-neL/?=5\c'$-.Kh?S4`>0g
Q'P?kW#13<XD/oNT*dn?6o*tFe+]_"1s+!>I?)ZPoB_Hoi=E%%m(E39K_3QaKNN_9+gGcVc<=bdZq)sH93;,8qA(K2H#P#ST8,F^DfcUFMWIE[WtJG(O
LUPS(f#h"ff%']un`dZ?4GW<Ei)?/Fd_02[%9X-UqH6E/'glb/^a&Qr)@6ltFmn+g(N96r-j*j+HsG6ga;k(\n]CNdYAOLWP"07GP,PnTFdnQCK9k[MQ
ld[]saFA(KHLT1c0nU.8i!"0mYK0S'$d0&4T_WGlb8):V'TG_3>6C?Ha(Z(]u^@d&s[1rD5*b1hS&-/Tn)VQd%OV4!;:SJ8Dh@U/EaR<\NObU_Lao)T-
Q_G`ab"skTX<J3*(-I[*WPt40$HD;mSK9g-#lkZB^_I79'Sho_M;,gV13nZ)uAYV2FN=qd1BkW_$7k)Y+S."eN_K6*<KHAY;O_-A2/1M&A6F^\&?52NN
F&PLddf)8]*;1o-']9&(/E:_BZSbK@_pE;)$BLWm\G+?&]`#?=_>\:ZAtdVX9Te/hQ4g,o+@>Qp[h6-8n4K<+Xk?f!%9\rfY/KaWBTKX>N`q>-ih8t\J
WW[.1*3(7X=Fr]oO#-6Ko)i$MeDqB,A1gTV8b5q`H#hUFcd5+MHm<&X7#'-dIP"l=3j%IT]R^"6S,e6F8X?`0*3.1I`aD@#600Vb1u_5?f\Q6`Kb[n<.
WdC%lI0>>j=;<0$dC#&+)+8l;ujJ.i<5A5JDmocHpLf)?Y_V3h7(SMdrauW``qE3\\RC57;qPqEgi^p/cEVo'5l?i;m7<>`[:5-(pk0fH+FHnGMo4IId
]:;Mb5YoH*H+c^m8aT:b$=VDSWLE1B'U07mhVn-ftghE[7@G1_0H^\J<;[.iMK+tJBmq!ioq[SOe1H?>[K^3s"\*p`f7YSRN,nF'M0pY6j<%+!8gcHkt
*ch@NTMfX:,Zk.7A97m.]rdF8e%"SXWO&+3a\$(7r$Q[q0-JgB4\_^T9;&*_lI?C3i5iLPTX0?^/kJ%<)0+@+=H8UHe)kE(__b0ZHJ(*6HT)NoJa'P1l
<tm]p\s06?O+@m'j&<*"/K]GUGE+UES/"OU=\kq0@Lg3l#Q7E`?O"dEMsslrDmfkrn9rscbOa;W+OuOWme0PYqTZeP<m8q&H_4M"#"%+&')[qP^fEB8:
jbe.()VB']#j!ROU7B6d!g\S;T&tXAVI;J!.hc>!k7?B5fFm!f:L9+nD]Rt^@-mn`6R)W[#WI>],_;/RU=>Q+#mLX%N?8UlhYnh2d<B!kk?VqDH/>2"X
+D,JGoH`fqY@tdCsF/jD9!a;,D(#Xu4($@9?$`'HAZ]!Xj"!U?k-.0Ng[qbN4KTTL87lHda?1nHTY`GfcnI4^VYbO!kG*8]ZFtB+]:Ga5$H8c_$:i_.n
?&NrI#o3oLti56trhB(<5GO&VMq(P[mlZ2[P;Lo=#G*!!P4^*6hN6U7e$QdekRRlG^QnZ,QbY@2%jl`)eZb%2_)9QEuM76:VgT(o.%2pa7OEur>%?$F6
Fq#oGcfADSdF*]k@rHf_u"IR:19c(?s]UA-@m@^1W@YQ<57OmsW_:feW3YpcY-M*a-H^ijV4P1t1/=;lqh#WbtV,XhFB!Tj_<6!K4"eWVUCR>W$F.<lB
312=`,h-3)_74+%^'kPtXq'C"@5,f%rLjR4dHn/IWWbT8_`2T&&#p2p3#+[heQcY.An(KZ$4m3"&(FWVRsB*IFAN"=TiSoX[n6gp$[/r6<)K*2TiJp'=
#e-eO'@OGcYkq8.U'!^1CIm0@4+pZ=`#00P+(aJ[=NpF2jZOt+`k,7lq+7#R!!Mc`6X)gJO5r6r1Z#di"r@2AGV;#D3urCXf3+9Zs-Fn5/Kq","i&EZF
`UD',mfL+bEiO^bMoM?P!a38gC/C(1&m?qJ)]/jrs*T)@s7"<TC3>4t.%'@=lYOqI5Fc3u$f3GY')#;WMF>3`FIE[j.X7b&b8dBQ"t-C_-6B;!sO"6E)
:4K[=D6H_=!AR?U$p$2*qO$L=K,(."H2<Og))[VU>aSR75YL?0gWHa"u4<[Ya@Q*XhSAWA`jD*emZ:oD'/!+Zb\=&cjb%<kc\+d_a7O7PLj>BYI\#c6%
GDl^m!=Zs/3[;qh;M$\DH),)_-XFV=>Df0O%<mEj9YlL"L_]tk85Oq(=Sp9Qn*%UL&7mIJ4W^!4R<HC,64W--3m%B,f081]!LAuS]PI,f(\bDt)EOY,@
"AImcB?)qGNK8fG9U2HU]\ipY<GC,r<'tB$MT;R/Ilu$55@1I0IC-ID8`.2UrL8l?FF8+JG4rtVDNS4eZ,Rr"5E!_H!`][CXBrSYWhF7^?Xq/q,L5F+p
%?HL+SV42n1+SK@[+3=Ra2VGMBnp,<IcgNW=^VVj%l0@OB]_#%PcQM'"_t#_jP]1McrSUoo@(+>qJ@9-:S3^b"?foTD-,:b=tkl'M)nqIukE%q1NLV`_
*d&c(C/DLT%53''7Iaia`ooYA,]c!28F)`SOpM<M]@@@0RWNS9*^GZnBe>.cpk*-UFeQFD)p9,Y5n'.r;:#WGL3'#"CAR5t&)jT]8=6FkKhs?*'W($th
imrW:0@,W'oig*Y.CG*R%nYMq*L;`cHDQ?:A+br2VAm.U3B$!lVdQ<&9V.f,DO$l%LA(DVe`%&e%J\P$Q6S,l]\l'X`f:7BAAYDYQYZ")`W$oN-)_iaX
o<`EMs+B6OAIi`,CBSiH(=E$,N<r,]Yku*aM0ni?OI4I=fH0Di)HV)&LdeR^*lR&t;^FG26!+7K0J)pGPisMAd:*CR_+QQ@gj7nRJ>^-@5m,8Ds1eVg6
M/f)"+Y8]%(0n_p:Njk:mZ)%spU]3%A\6h?3#,W56Q[e)^Pc$K:H5OWRo4nf%5"^_Mjmj]`Ho*F&ka-K<4q0?cV;\a=jJj;Nl5,gK[.55cdg]!-^5t+H
)jVPkrmf%L#K,C+e:$VP_%k=PqlI(L=052LpP=dW>P97:H,;5j^QdTE]*DfaJec7/MF(5MS%&,dOjQR5!./!Q<:GTFo^mZEk%Pk;&,WQLG0<MUd^e41A
#+F/[?N>cc@NLjo`Y]$9*!q7W2".SLi-M0P05/M8Ii7.,A7_fM^+S:qdR@29#IO`dj)LaBY*%N"Qr=3Tt@AJoOli=-:l_S3Yto!K#D!<h:C8%0MM,GL/
hTNP4LGo8[a&<)bkEgG:?:OhRH9nBONQI;[Xsq4)dR9>AsD!h\8I'o#!doMa0;j+OYtGY@rol5<L";@)7_j-$1GMcCQ2OS/qBht#u_B:MAY5gDM=%5eQ
q]\sjK.W"H`S(S-b>[Qu8ml$dJ<Ei11,>@Efs/[.oc*V$@6dk7YL]neE[<8A-J46@<<o$+@e!26@B0F+Z(71oE;W1$NYT&96@V$S?fnQJ_$Rc>T5spaW
/q-+_UM!T7.)4'_]6B++i/)iDMS`=AYsFSZ9%5E"3E=BaNe@"#BFMI"=2ApNc0#7.P"!JV8WM;OcuHuI[4,&f'K(cCF`meG(EMW!KiB\4U-E"Bg[Rn42
qm$]Nnm.cX@ME5'G$I:R-G3/G':cId!iq;Pj^Z"J="dqoL1D0IN'b5Ll8`iKkDsBp"QlS&o:Jf4Qk)-Xj3,(m:F!$%P6=BhAn&LElZ(E2!1VKR12\a%T
7Ce6?+[p&M9u.48`pS;T8hIN"XFCikL9)4cTMB\%;1J`jCAk0gMX2Y//2k/c0d7.0+*!gO<Pa?0,!O[tGYD<3=h/M,_QJm.-^YdP2suk;nA%W+1IsEoc
VY98%"C>CS?@F"O;m`pKui3jQKM3;li_7kG;;^@HP&*/s#e`"fU0j!qC0$J$p_bWUWF<h88Whhj(*D[bnFX#Sjo_p`cn9AT4.4b(9H`8YT'r_;H@'P\m
]3sBSe(Q*Yg;K0TBIBLe!:N7u<D^5knJbafmqVZq2!5TOu!=`Z6i5"&m<Y2aXlm3XP%UfkI3QGEf`C;^_fU>@cC:i;NiqiZ]0=QN&Il*00a(R`"Op`k2
94\?d#cu-i%Ko'X!^jjf<]5S.>OJ*XihMAF^NsY<W#o2R>5((d#A*[HPW>[%L/tV4pK;&K-!e)=@Mh<D:U*Ep+K7[BUK@!Y4m#P(rl4_rI''=tMfc:II
%^E"#gp$i%F&cMkUFfg&sP^M"ngdc^W[19R_c.G2.'t@4?#lIi`-2\XLDJmIq77,mee!"EnAe.][3[i>d<;:6q?oYI9dHk-m.g,Os:VbW,[qD_[rV)&<
+GM5ob<EF,iE2L3&E\MNlpo%RS`d80?>`$iLaa2$;$:T\clC0L++:0r[U.#H+[%d<Rtr2$i)N[tSk;a(Ecmc'T`'R;[S2F16Gh<4Gh:ouNndD6R73/Eq
0oO+$5SfC7F)ggsM*9mHIi?XlKlF_KN;FLG+2/j01CfCrfuA=kOqHgV`7SV49MqG,RLU-?>+42#qnZta$C3(EdjeJ>GkP\<qt[p@n@R4.E,6,cb8nYsS
P5j)3nCI.i+lLP!IDTZ)oI)LuLPqkC-i@'VAYfV[\e"`O%]U1sM(5:In<'Z^#BR4;@/Q/^OGCQoiNMQ*#Pcn*OG03L!8kY'>I4[76Uct<NW%FX$/qXRt
=d4#5/Deckf^(M`/;J0ORA=Z#2,cjm.!QJTA1nK`+oGq3I@%)hJul'DXmo^LDN[P(CAbFXJ$SR)kt@$"cSDBmHr3e`^-Z?\KsjB"-mY6X\p2[I6q<uUk
c^mP8*.lOM/AL.n.3_<]571%=0@G!B)u-nqe-'XeuA7to&GAa`CYm)9[W:J7Q)O?nL@b6=(@c@b)ScCO_`n-K5giY8O<!;ktACPYD,u6eSmq=RWm8MPG
L/f*E1RD%[S%p)?^\oTON8rhdicehaim[PcMuc>W.]j_*1;VLkRGX(=kQund0ta6(1RoMb:A`Me7j.e\JC<[WIHIk0U9"-;(%;/<$-;<4YmPh!DKs,Xj
:1HEndFD@W7b7j[e63/Q!qX0g%^Ta!Z,$gQKWgkN$D"'_.J#pi1"<ksqIic?73$-mZ&r3rt7-8t#>gXGfX_j@P?T@D!1_:H2RcY&j$n`V'LNP@>_!:/#
\bJn5P$Ctn=J@02Zjd?(8o:m9p)lb;&?W8s9X$AucH5F%3D`cfilui';Dk;9K<DA&3_FLa,j^$,L37rj7DqI(sV@5gLF?<bZ]$EgsaRuk.%TBuHd7D>L
F1GUjcgGJMgH'ipET8%m=G8,NN))[QIE`<&l0Zk9pTFC9Q[6\FP$)@pinlIsKa2\`IIsZB_Z,X.%lt7*U=KBm9TECtjA74e:2CmZ07FF%NVQ<-Kt_RG!
`YYe_VC!)gOFYgQiEAoM5KCC$'uf[[ZRoUQC7AX[Q7:;gmA1G>'=&\VC/,"DRX0`d#.L=d/>ht4cHrm-!R-UN%S2/\V(AdeYXFmS*Gji!f40c?Ur$>Qq
3@I@9e/&n67:DMg:a#iUf#2Lp)[#iS4Wn'fsC$(obTkdAp9?iV8C??417T+8l'-Kce=ODOJ$+.TA-M[TpqM07J9tX.K6s!gnAO:S4Whr8\+$:Jk/d%O=
)I*4JX+H7_>kS?!je0(Xi*6B;b[;b'%mf*hY0YIHa`Z"a=uMR0WRVGQjYq9.7`P&BYBrO%j+CEc)d9$:j248IKWn*k*Ae47W81UQ3!C9F&n0^XcHXB'L
-qP[.q4anWm>E0>3[Q`<d'"cQ"pc;qoW#A>$Y&@/&6PPmbh/Fj]7%gu=/eNhuZhLd`,!!2uYghgrK@X=]?V+__`S\Ej3I^cobN\#2^"<ipQBG`6RoS"=
LQ^9-TWE.kBpl@Qqg*7O1+cK>:&_da!PpfTTjamk^^U;J!PL2*;L).76A0cp13d58<im4:JW+It._(C>bNlP@74@<(-u\6X%&M!il!nHA$VG93D[t+M^
,\A:H#]4cI/_%BbL>OT]Dm#TSRnH+GO3L5>:d6<n[mF4QK.^#Lb:/6)%nHk$l\6PU0Y(tX`9(=3q.1gju:LAYHqq:G42N*.%V:3mZqVLOCpOsjOR5FNI
Hc#g1itFHW_;,O@i8kKlOV<fs+Z'c;j9CHXO!uLknt5oU?&-=3]GX)$X'R%fa$IXPkQj>i5gP[rM[(J=FALaJaon;\;YC-X'hJZfcSUi>T;d_[!"Z"o#
)5?]nG1pOTeoDSNZtF+<3@>[qcJ)<`H_htOnT[4;9&H=K;%q!;G.+"5B),<Njo['[*riO-7LhK[:K-B*lJXbTV"EFU'k8HltEWsaeZ80@XZe8J9N]1Pm
R_<ODChOiR>]B"$IKb@[g6>;HApamA,,?3%/a6H\_7VMl`d7=(*nc62Ze%65gX\`j<9.mPoZ+^Kkmr&0k:37R?9DT_8_!XY*k=:bjl&V?KOmfga4MN[N
G&MB;<cSQi\J/SZ\FVfF"$c-1PcpLWeK[]MRW^8/H0Ak(b,SRf6WDuMXO/p!l:QDQTl#M]7UgD$phW;hDp^,J+`gW?kDT'YnV]7e?kB-8!1"[FM7/!B)
K)XZ*as'\pH4;SM$!PG8LA;gif5Yho+0O8r56JWr&=0#9#J)3Y14ufFh.3Bq&<ES<s-WYk;+3nd*I*FWVjO=DXbIi?DB_2B5pQeUB=pYm!E=?_L=t9\P
UFie-sAnJHrQ4U-/>h_lF@8gp6Q'[$b&_L9uY_X/%jQOH&q2GkZ(bq5DbWELDuRDbTce@]![aU\\A&QkCQEjOjh8`3uH\NDt$BEP-i4I2qrWB3-#[ROi
%!IU/'I'93\M!*(3ted3ZH+WCgLS\YLLBWM?o6ktFkK;fXSbY5+&$a#Ji8PmO]hH4hXdDhAQ5_]VB)i@h?d-42_D5(A<e)M?6l%.sLo:a0P]=k'Y<oZq
@#n\P`WskCGksi#Jqh%^h&XsgY)aP1B@[D*jm&,ITrpoCPYhCg&Xr0m3gqX1]b8&suAmb5*XJ29bE;8J8S&=mVjOL<Kj0Pc)Isg\Ys6\S`m%+"qGOZFI
[6OBbD&48uiSNum9)2rb,A*_#0*WN?;h0(@^)DZ3KR:G]5(Vaj^86R5d953]LqnD>"E*!V-n3drR6DaLU#n8FPot\qa(kd*KKi!88BT6m9%t5FO!'1WQ
&d]RDG`NCYuJfN&0g5JN:o<?[M*L;?FClL-FG+o9H6Z$)48*u/kV)I.Q+c![++lJn2VJPe4dT`N4m=8,a8'uoHC<7R4Ar'LW?B8erI'l/N>'5I+]U[-)
stS:NBu,CGlkaVmL0/Hatg-d(0$/K1(4+8Ti:6feT['0mVB2+So2P@/=7i6PdC^VioEDY/R5f6[="1A?]3nW*n?mW=^XJ)&`%D@"MQ:4F/fmFd=2?4$Z
0g?nl@5OHbS8&d)**$T@m31.b(5M!a*@!$'<=,VYpU20/0J7PHST);,#><b/9'!cJ_!g8#^t?!l%'l2*K2H1MD'1%HK8j'd>UNj[')10<#OKRi20\fAX
[r/gD"rA;"/iP/p4(\?U+I&&$knHMS>=.KV!Y9P9bp!F'u<=@^>Gd/!_9qC^h#+7e,o+WbkC*Y,Er$3V`L/OUr^_-epOP%rg#tfSRXH.rm$t8duRc9+`
(q!h:NSPm6QkD(>2/Y56d,C-GSG%#Df#-`EB#`gaMK:,5,,$M9UYoL"fHHZ/&2rLo5fjDlWUF?"!tHSS!Eq'iH0Du=8l(6Dm8AG"M<^cAaaqJtoK29!$
LM;k);.#$7OSDgT1skl!<Y$j9IcAF&bcotp':eX*r;AbbmW"Ace3F1UWSI[f[pQ?m?&lJ7Y.aHp&QYD+me0E9(M4I4$ah!):G.qht&(c3"):P:^Y3nnD
2"7CiU-`pHd+r`&H(,5W2"><nnU<]*S?E]kT-\#AhdH58oP!AAr;tbfKWNFbBb<$;4m.QpY.1q"BW?pHU)VJDSrJMAk'/-k2Ei_h405(T.<K;G`8s=@C
T"hOl"8nf];\/6n8[KTUQ$]/*dRi5$'O`[#M"H&k.On7#Pcg]Ep[lCi>,DtVOMV4PQnF[*Ld:WSf.YHP@;U5;sC:l,E0h1L`N_ktP;m!;A3nS(JX0*(+
Yh//hqhR5FDc4oV>WIU9`XnCPGWtYnGh8?[=\V#T`TAbLPcr7C-FAKr#d],D;"1IjkcNI(m8_DTi<c^Ri@Bk$1?E;R<bDZW^Ij4Ug8r1Q=18eSSdq#)Q
DABW<:9LsKrMWG]?&$-JDYKsO0[[&p:`!R#I*alu93V[/]-Y+9SZa]M4?9!YXUtsWA\#%dH]e&eef<O5'kDTpA\8n?QQ/G-S3;?#l7i%io9XA+9rIdAU
cJYU^PB?24"2E3#@g.^Ei;I!fjOI?h/2)T@Q=T-$[Z-rE/H%$ATg4dO2?e!@%'nfOisu?MD:>SFcu0l%7cC!o.YMZ2oLVJ)!&JJH-H8Ho3'DOQk!ct6u
mm-rdnm8*l';#0`)I<!mi*5',!L0X-EulV\E>,]!DB7*Wj_A+QkX78,-/@6sZ'8OB>f&?E_r$e=a]Of_9GpMqE<?c<Wdr.,>.!<NK#5-Ef&]NokljkVR
44R8CFd#"bE_>`@$31N(Gb\Dm-q%2@WX4]ISA1h2R;@Z@>7a4^AlFVET+W.'W!).)7oh:oT.Tm]u/h6rnt$`!kUe;A7+-FWrn!(j%rqX#kBCYPXIr!?(
r5.>)k14@1,_20PQ-I;"MKJG$(V,*#7Sd9Ytgp9YPcO>'^/W'u1MjE'e]OK0U%F5F=<uN>mBSfUi7=iq,6@VYsE432uODLBOHO'uiGs`jgAkMQ#,^h-D
[H`-/?Ct3i=V+_#K>/Yb!@n;d/"<^*"F3Nb]3h;=r6)>6mNh2VqcE4rcecI)^3G*MG`NO>GclPpbC"<ACp/b&P("0]53W=,/cqe#m`H[%!Ei&3@O[cq2
rk/[#b%001fcpe[haBIGACq&*ugBBKZ#Rbfs"T3qE12tE_CYf1(.@G#9N35FPRE&<c3'^KG(>&%H0U`VOk[,Uof9j-i*)[]!rB.(RQ5U!Mj!rM-i4N.S
F,>h')YO/=(m_j<^Z'6@P2`K4$q6XihV6jE>LJgWCSdk%l7*=tSX"B,*j:pU$!h8J!rjTLGEVU9a20VNP.&Q=RcES1V4M]]^;^,6t9l0$SY5>e?$/;#V
D\2XW8Slg&<oN6.kh)d$jc](NE5';$ka&Jj8>rt-6FhRu$m0[NgZVBiEA&:9`17RL.Jc;oie<"68WBN*Zl3/P)WOmPV*m#!2_XFYJIZ[(ig;NYKT6Oga
b`AcZB/<fE]gD^kdH)ibel%IYZ5a7.IfgM*;hf1<VDhs.R5`m^jP0TJ_l3P6>D1*[6G>0?8%JS\%l%Jkrcs-V$BYKT?JPNL"9oR:[=\=m]OR`7gKYR\q
I(b'Dj>@Q'A0(0XGro@d4V$A%FI[GG8og_6ftTOKFRSnkY(s'Yp*e+^Wfceb(rY8`HU%.6?09asq%?Fi`V\&'V+"c^PfgQFr(4goJ.Y3,PX"qjAh3%Y9
bm=Unp+Piei41e'BK>tFk<VP8o.&K"?J$]'j:'LnY-tYmX/Ua>#30"W'/_aBMY6:4YChBlLCC_Nm"BEPB#7TC@GI#iTT4qn]>e'>HMeNq00N<c5;j!ae
pY/iWSU24MHji*H)iVA\b=6!5`l/!='O'Cm1fD>F"\T70_NpgNa!8P'+l#l6pd8cH&%er;7t:[U\`V,aOSVHtf::j=0-7%Vk2T]$XP$q-'ko+Y=A`kX]
e^Sg:R6Z#(=7*]RSpoEH]<_"Mr9\,GaSb&YeCbDbj08/ADt#@4\J3)DS&rWt9C?:;M]aiG)h5[?aJea8Y\=MJBQn?)\#*.?Z=(\I(\&Z2Ne69P:m">d*
inX6t0JTpkJ',_ICoofS3L<NW5"f\Nk.CN`33@TY6`1)5"7i-#qGD-_F`;s^1lJcLE4+F)\:pZ%E>(Yt._-(3[R^Bg'UUn+6*as(5^d`9,G9FpCiNB80
hL7O:er'\8-U([HG:p0KaG+_[ntU7N&B7IV-."[O4#fL%'jhQ>OBuT9$<Iu`X=8;\H8Ss)A;hCbY2h3HFS3TPJ,^>B[eFF_Z\H<s;P&2VNbR@4WP+s2@
Qct=SSu<F?HusqJkr=/q[2FXY>FG'0L<IcrdXsOs0r"RJT__,^]1eCa1&K@[68i4k)_#eLIFCsRGMH(^P>F2<5-?)(YC'WTlEO'6fiCdMPH9]1MIINCM
&gQYhN#c+4f&M_U8Np^aug`3gFgAqqYSIaK%L(ctZD&Cs-.tW&s(YMj>Ip:`R)W4:ESQ#:kAqKcqc.@>+>s-Y?;S1?FhKnhI4P$^*Rqnq'7M+KcS!hCp
bie7]\"Z%/qE^WUNn6'D^)2V-;'4%hK9'MUIo1!QOCS&nnAY"a%1>]&k#YJ-;-$Yufq10h$nR0'AuT>J1M!_VJQYmM+L*d.A)^t%K\"JT[E_!%!NqLPW
`L(0aHQh-\M,_1!;+or?knNdg`>EEo&/Q)'n7ml9ZAU%8ho!$Ve_Zbd8"G1qOS>%Nq_=TRuUKd<oWY",-@tSnQdMpJhgsnMI5QB*D3'Zm+40<.J]tW*E
%"J;boj7nOjtIK$Z)AUK[_7H)_>6sL:0hJXa3)Kq0noc=[)G(XIUjP\-lan'f-5<M,?JE&-bU!pP"N1gUn:J>^T[n.Xp#c[lRfkbqOYG<:h%W8V3Dmlh
RtDXB1!"DOE;\CTG$;tW>iBoW]VPqW?Tim3<+$VG,WaK*,"W8j7JJCnsdQ<S_BdB2pIhiPTDXM>MYlo5NI.b-?%DL6JQ7ag&AZ^&T5`C'FE^=SjEc"3`
qcL6A(>:nq]!S))l*ma/\KV#QB1@fYF=M!g*0*Vl&96<&ob-n&bGUorUbdo9?]fdLG1f]!=ok'*)nsEOf?"]#BeL_sP*NRLFbt>EZdj;,in50\92C]dt
4pBbc3Rm/hS@2.4.\MJfkF@q/5UbI4[n&%W&dn@U:X\N#r1)dI&8dFA\gEdA:63g2"5C(CbQE-7;$63C@/R[YSq$#-`#$%kN5JKdIX:`$]/AHFok`BTq
7$Q:a1G[PD3a#7m?g06g%0f.F<62Yh#j]59mE@ipO]g5ON":2/a*#4GmPR,j^nPlT`6O)BcN3<[JYI*EB_aU\BXAZKqqM[RD(28o),/J$.9RQ<(kP).A
bPX"YG(rrm;leUBHV/T9\<#LTFA`/4#NXp"W$AQiMC]VjJJo-X%%0QTCaQbChtP3#M=mRm'rnl6*damU"L[G<)2GRq*`Z/u*n@t2&(WD#j():S[?Y\@6
iqu@p>h]<L!a4'?U)i!Ku>sBE"Gq"1);tPWFE3P>&Xh5S;P5R8`EL0EA)(EN]8SjY"o->&_n#QI,'B39k>77+/\Xo4WW^L#no1%7E[#bE#P4M;]U.m5C
N[u,7FA_8B5b&5n8.IHkmE"/eAr<9jl!j&iUh>"%0oK\AAN]gLN@X^).Bo%rpo&^H9dXJ2R;B1TY$n.*0kJJk6a<Z-:5R;3kPD->:;S)5=^"_Oa-+>)=
k5$P2R8:lOL^L?DG[]F6*CX_(\:]YlMPGJG%#;)f;-54QFCU+oD?Tt/&:MD/\R.UihJRrh#Od6u(C.k9!@qoiPQNjZ,CZ&$sR>5PP2gML<L,q"9/cp)f
n"H)1)QK>H*hM2&j2X33^J)mV?*dh+$B1<Ye(bQ'mCCF"H(lkn4?fWBFm\I!'+Hfs."4)R`hI['8@SVPg0a5BT%A.(=](>OQcDP>e\dpKGdJZT1YkOX6
mu])>-6<LJ?sGl7dns=aNN<m_()<X4(Zp*!kUGJEE&+Z3WBQY-OX<E/iL6WSl:6[loTuNn&%@FsQb9+L$F&S8`^LMl;$(Fq-;aOg0,,q[p4S=i$[rofW
q9R%5uPrr<.q"i20R+D&3Noq7s%tagS$UJ-E/e#:!J!6eQ+=?7EQD8o(=?/FAjpBlZVC!785B^$QeGAGV$B:Gl^4bA[>2Y%1!oBM1C.(6D^5@QTBVH#r
B%Q3[:b_@_0:t-b%m>KZasY>=I=Y$0$7n-q%7hCV7]nMp&VIl()Du"98/:?Om!)Q*oPW3WBJPTC'fEEEJ1jglHgiH^)?-'\T[;#gnk>lVn(=rI6mn^O]
D8)GkZYQ9Ime_U&i5akVK<K-k=Zk_<Zn[o0J<WSpPP>jRka$Zkj$5S/cS8Vnus/m)ULmG7h;7^Ei_J?MJD86lHPaO*RGhqImR[$h1>os&pgFE6m"muNK
)s!5S;Qp'qgL4=[%iW%lX%>.k1P&idmo5ZWq5MdL3>p?8R1qZRZ"$l:_&6,T[Q<G2I!Nid:TF?.$dXJWM_D#M1.7,IppZ]80A+W5d<G+3\XTUm":HQ_S
<or@o*-RqL&KXH=Zi7e_bI=[8:]9L(ZE7(NjQcHRmY';)Qc/P&LMA+gO,aaEMZ'`Z<IE7M.ho2Z*8Cg9oDo5n5<OFZrp]L>i0Vp2s4^o\f>%:WJ,@u-s
7a;,p&FgA?iTHLrq_-DmB?QWDh%`#r'pP\o\ep=1ZP:>YD;R%o_MPj<r'gTa/u/JpZ34F,V,?Z$[1$-q9DL29Tb%VVi!H-4?HXm/p)DOM;lUB;r9g@=%
,07d+l/qW0+W'NWJW3?fWV$c>KuP9<3uE9.?6@&<]2?UdBpj=-ZR%WL2G:H/S']4HZA/U7lHQQ,8VKV,OT><3$tcs7,Srl4OmaDH8?`CYD*Gl23e)7/S
Y]1Zc5QfBNF38^c"W*R`,)EXFB`(TiqkZt%<V*I-#a0W(HX7aoheJZ@fB-l,Y0YY]j:3akiiD+r]FF(9iT$'"T=iUbMS6E+k#OWL#4T=m71H()6L'q%o
Bd!W5CL/%!I]Dl0drO.?uOO&<,%&1KKL`2%\`cI-$r2%7l;efh**RKFl-Jko![4cSq<]N3UY4p?-gL.iEVEdfL/?hs,"@Z2q];+)@.sSq.rURMPeMf$N
@\oi82`4+R_jk;%e8nAOE''U)oY<"t\\BI\U>8o#YPQ2?WfB^+euDXt]WOHps,_]0WR<S/X=$!fr)5Q7r2"H'U=@0m05*CJEBZ.t-PWec";J)k5=Zlr^
kF'3QiYc`-]G-!'p/(K8_l.IBPa2X'!G>I4U@/!VZKY3W<Gm.]/VDT16kE"Q?P/)'Y?W'D)"aMD-J)FNR.CT,Wm^<EsZ&'ZPi?4.4S4JZ_BuDL3,'.bA
'4d.lAii';9"O(*(a4M-D$i'JV5`GCF>V-::8eRQuOhV=pC'&XKG$ltE!h#L_-]S7EtYT'fm3V]YB@40J=,Qd%$pri:-+0FFif/,7K0A3iIbPJFo%OU@
>tjW[ohd$+$2pZ%fof888<ah9@Y>!]XHfe]j[/Dd.A3+3Z\J*H>%^GWdW_qf5KU>"X6F)(h4IS!d"(qFDb\m8jipDI\ocl2'W1+rGGThFduQ_#j:)!t@
mFt6:dk:-+dc@Y@^7$K!sU!f=-AJ]8VEV'Q8+\+;rA@*]EPQAR(pf*ia%,^$mUKW!;^peMh:Q4bcC>2Y?PS,hPUbNK2YLsc"-YK>CDF6'&as;nAL'U[e
D?]5X,F_tBbJX;8EY5!V:O_U[V*fLL&icYB0HiB*WDnlD2F$UI]RA!PgX@DL)&g:X_`RQ=9@hMq5#p]:.eQUq/Z1nKX<la4e94PL/=Uk<7eqGa"%l"cM
>OPrlK$,KVo>R^YP=hqOM[X]k@Rd97Q9CL.W)2g2#Yp*<Oa7g4TYeG6r/E9_'Wt/#K,e>%3uO^L[DP5lR?UmT-iB4R=]e"eOP>6V7dW@e!.sU3JcCa@N
5]fLcmRiaco,VER%"F.[j93(nf;o2O+f_jHW0ZjkBZ+V:lAN<B[6@3ShA[6,4Yoaeq8P<Kur*kOWo`Kld/Jh6F2kgoGBu$fp'&`aWdaqA9r.b]%.'^)/
+56%iqc2d#VUb-Bn0U8*D(`1OXHRshc6#j5q2C+Q4_3A]OjHVtWf/$iY6'aNT^D(c%5:N4ZR_(r.hcDT$rmS9qJZ2t6n<4XgNNm(!:I+Cetd*;EWJ]US
HSY*g287rXc'&N*2/VQ?V%k8]7.:(1s:6sWA;7d7<F\JFLA$_V+i:%e-EYt.`+Hk\(40qn[lF3i.lJt2g(&@D>Ua)AfoIE0@g43mXG=cPel>s%UM%`U$
ZFc\+Y;qU8k#QOG]]sUP6;:Mr[f`3i"Y]E#q\*=^i2$Jr`HT`sG,jC+FBe_I--V?$,cKAdS#Y*a+YsK*n:$T"EM35Xgk7n/ptZ=MKd^FAJnK*'h=]lEO
o=D8QWHDB]fuAC*s_cBB^dR#f"^t\IUMt;e_5@CD`u9Fl#_.NZ^0DBIb]eXGCJ>,r+eORO8MX8r[RJ?If+?L0DtSa+FS_:D<1`9O2$VN><i,d?FrCVDV
:&7U,9a0D;fgRE.]PX>q(&q5(Hr67ND`K)Zl*'\4b<4\or9^C(D5Z1*XYhJ#3mZnQ[183"Ccd$r8Y>.a;)7.,md6HgnY?>8pCgOc<E.-O(2mcPPX25.3
ZE,;3h>[Nj,e[_M?]b(&mmQ1+sLcY#Je0uOp[BUN%G)Hpdq)I:!@E$kI/Hej^JfQ16*Za]ZDb?X2Y%-C!`.1(4<2J-^!<@5'XBJ!%J^4ltQ<O$M(lJ:4
$OGCmJpbB3G53#W!7NDmfX"eVJ/?_eB<@pn)]49EgGml8rO]/NrR8H^UZnhH7H;PV;_,BDA>iXE$Q9;>9RUeH<D5%2[NKY.h"UU0S5PWP#TW+&-5*SjF
+j1hR`W6A)<gO2/44c,.3f+]dlHPJeO5;b9kes^#G@UZ>glM/=rtYHZ(&L53ce#FO#!_"`rbM<)2YI[?kI]CH'E!5"qgZigHQrd6^-,2hC6f%O9q0rQn
B;$-a.01hCH;M_oI'cJj#_kspMd&8G4Y^YY,4E&h!Z/ZA"H39'13]nX@9I4^cYpE/ru;'b@BY-njrdj%9/>9_LH2Y)XIf(lS.+1G-dq[$(`.$!]!K6`(
s;=-CFY7G3HeLO2Co-jOF[O'''
	exec(zlib.decompress(base64.a85decode(_SRC_B85)).decode("utf-8"), multiCMD.__dict__)

version = '1.74'
VERSION = version
__version__ = version
COMMIT_DATE = '2026-12-27'

# The directories a non-root PATH often omits: smartmontools installs smartctl in an sbin (e.g. Debian), yet `--sudo`
# exists exactly for non-root users who want SMART; and macOS keeps diskutil in /usr/sbin and mount in /sbin, where
# cron's PATH (/usr/bin:/bin) does not look. Nor in Homebrew's bin, where its smartctl is.
SBIN_DIRS = ["/usr/sbin", "/sbin", "/usr/local/sbin", "/opt/homebrew/sbin", "/usr/local/bin", "/opt/homebrew/bin"]

def find_command(name, fallback_dirs=SBIN_DIRS):
	return shutil.which(name) or shutil.which(name, path=os.pathsep.join(fallback_dirs))

SMARTCTL_PATH = find_command("smartctl")
# Not found: run by name, so multiCMD answers 127 (statblk's note names the command on stderr).
DISKUTIL_PATH = find_command("diskutil") or "diskutil"
MOUNT_PATH = find_command("mount") or "mount"
IS_DARWIN = (sys.platform == "darwin")
MOUNTINFO_PATH = '/proc/self/mountinfo'
SYS_DEV_BLOCK = '/sys/dev/block'  # a link to its device for each block device, named by its number (major:minor)
SYS_FS_BTRFS = '/sys/fs/btrfs'  # a folder for each mounted btrfs, with links to its devices
SYS_FS_EXT4 = '/sys/fs/ext4'  # a folder for each mounted ext4, named as its device is
_DEBUG_MODE = False
LSBLK_PAIR_RE = re.compile(r'(\w+)="([^"]*)"')
# Output columns that come (at least partly) from the lsblk call on Linux.
LSBLK_FIELDS = {'SIZE', 'FSTYPE', 'UUID', 'LABEL', 'MODEL', 'SERIAL'}
# The columns the note below names (SIZE and LABEL have their own sysfs and /dev/disk sources).
LSBLK_NOTE_FIELDS = {'FSTYPE', 'UUID', 'MODEL', 'SERIAL'}
LSBLK_LACKS = "FSTYPE of an unmounted filesystem is blank (-F keeps it), and UUID, MODEL and SERIAL come from sysfs and /dev/disk instead and may be incomplete"
# multiCMD's return codes for a command it stopped at --timeout, and for one it did not find.
TIMEOUT_RETURNCODE = 124
NOT_FOUND_RETURNCODE = 127
NOT_FOUND_HINT = {'lsblk': ' (it comes with util-linux)'}
# What is missing when one of the commands statblk reads did not answer in full (see cut_note).
CUT_WHAT = {
	'diskutil': "an unmounted device may have no SIZE or FSTYPE, and UUID, LABEL, MODEL, SERIAL and DISCARD may be blank or N/A",
	'mount': "mounted filesystems may be missing, or listed with no MOUNTPOINT or FSUSE%",
	'lsblk': LSBLK_LACKS,
}
_OCTAL_ESCAPE_RE = re.compile(r'\\([0-7]{3})')
_HEX_ESCAPE_RE = re.compile(rb'\\x([0-9a-fA-F]{2})')

def debug_exc(context, exc):
	if _DEBUG_MODE:
		print(f"DEBUG [{context}]: {exc}", file=sys.stderr)
		traceback.print_exc()

def compile_filter_pattern(filter_patterns, status=2):
	"""Compile CLI filter patterns, each on its own (joined, a flag such as (?i) in the second one is an error from Python 3.11 on):
	an object whose search(text) says whether any of them is in text; none at all is in every text. One that is not valid ends the
	program with status, and says why on stderr.

	>>> p = compile_filter_pattern(['sda', '(?i)NVME'])
	>>> p.search('sda1'), p.search('nvme0n1')
	(True, True)
	>>> p.search('hd0'), p.search('SDA')
	(False, False)
	"""
	compiled = []
	for pattern in filter_patterns or ['']:
		try:
			compiled.append(re.compile(pattern))
		except re.error as e:
			print(f"Invalid filter pattern: {pattern}: {e}", file=sys.stderr)
			sys.exit(status)
	return types.SimpleNamespace(search=lambda text: any(pattern.search(text) for pattern in compiled))

def _decode_proc_path(path):
	r"""Decode the octal escapes the kernel uses in /proc mount paths
	(space, tab, newline and backslash).

	>>> _decode_proc_path('/mnt\\040disk')
	'/mnt disk'
	>>> _decode_proc_path('/mnt/disk')
	'/mnt/disk'
	"""
	if '\\' not in path:
		return path
	return _OCTAL_ESCAPE_RE.sub(lambda m: chr(int(m.group(1), 8)), path)

def _decode_hex_escapes(text):
	r"""Decode \xNN byte escapes used by lsblk -P and udev symlink names.

	Escaped bytes are reassembled before UTF-8 decoding, so multi-byte
	characters escaped one byte at a time come back intact.

	>>> _decode_hex_escapes('my\\x20label')
	'my label'
	>>> _decode_hex_escapes('plain')
	'plain'
	"""
	if '\\x' not in text:
		return text
	raw = _HEX_ESCAPE_RE.sub(lambda m: bytes([int(m.group(1), 16)]), text.encode('utf-8'))
	return raw.decode('utf-8', errors='replace')

def parse_lsblk_pairs_line(line):
	"""Parse one lsblk -P output line into a {column: value} dict.

	>>> fields = parse_lsblk_pairs_line('NAME="/dev/sda" SIZE="107374182400" FSTYPE="ext4" UUID="abc-123" LABEL="boot"')
	>>> fields['NAME'], fields['SIZE'], fields['FSTYPE'], fields['UUID'], fields['LABEL']
	('/dev/sda', '107374182400', 'ext4', 'abc-123', 'boot')
	"""
	return {key: _decode_hex_escapes(value) for key, value in LSBLK_PAIR_RE.findall(line)}

def populate_lsblk_dicts(stdout, output_fields_set, uuid_dict, fstype_dict, label_dict, size_dict,
						model_dict=None, serial_dict=None):
	"""Populate device metadata dicts from lsblk -P stdout lines.

	MODEL/SERIAL come from udev via lsblk and are only set on whole disks. A device goes by its KNAME (/dev/dm-0), or by its NAME
	where a line has no KNAME: for a device-mapper device that is /dev/mapper's, whose link leads to /dev/dm-0 if there is one.

	>>> u, f, l, s = {}, {}, {}, {}
	>>> populate_lsblk_dicts(
	...     ['NAME="/dev/sda" SIZE="100" FSTYPE="ext4" UUID="u1" LABEL="l1"'],
	...     {'SIZE', 'FSTYPE', 'UUID', 'LABEL'}, u, f, l, s)
	>>> s['/dev/sda'], f['/dev/sda'], u['/dev/sda'], l['/dev/sda']
	(100, 'ext4', 'u1', 'l1')
	"""
	for line in stdout:
		line = line.strip()
		if not line:
			continue
		try:
			fields = parse_lsblk_pairs_line(line)
			lsblk_name = fields.get('KNAME') or fields.get('NAME', '')
			lsblk_size = fields.get('SIZE', '')
			lsblk_fstype = fields.get('FSTYPE', '')
			lsblk_uuid = fields.get('UUID', '')
			lsblk_label = fields.get('LABEL', '')
			if lsblk_name.startswith(os.path.sep):
				lsblk_name = os.path.realpath(lsblk_name)
			if 'UUID' in output_fields_set and lsblk_uuid:
				uuid_dict[lsblk_name] = lsblk_uuid
			if 'FSTYPE' in output_fields_set and lsblk_fstype:
				fstype_dict[lsblk_name] = lsblk_fstype
			if 'LABEL' in output_fields_set and lsblk_label:
				label_dict[lsblk_name] = lsblk_label
			if 'MODEL' in output_fields_set and model_dict is not None and fields.get('MODEL'):
				model_dict[lsblk_name] = " ".join(fields['MODEL'].split())
			if 'SERIAL' in output_fields_set and serial_dict is not None and fields.get('SERIAL'):
				serial_dict[lsblk_name] = " ".join(fields['SERIAL'].split())
			if 'SIZE' in output_fields_set:
				size_dict[lsblk_name] = int(lsblk_size)
		except Exception as e:
			debug_exc('lsblk line', e)

def read_text(path):
	try:
		with open(path, "r", encoding="utf-8", errors="ignore") as f:
			return f.read().strip()
	except Exception:
		return None

def read_int(path):
	s = read_text(path)
	if s is None:
		return 0
	try:
		return int(s)
	except Exception:
		return 0

def build_symlink_dict(dir_path):
	"""
	Build map: devname -> token (uuid or label string) using symlinks under
	/dev/disk/by-uuid or /dev/disk/by-label.
	"""
	mapping = {}
	if not os.path.isdir(dir_path):
		return mapping
	try:
		for entry in os.listdir(dir_path):
			p = os.path.join(dir_path, entry)
			try:
				if os.path.islink(p):
					tgt = os.path.realpath(p)
					mapping.setdefault(tgt, _decode_hex_escapes(entry))
			except Exception:
				continue
	except Exception:
		pass
	return mapping

def parse_bytes_from_diskutil_size(value):
	"""Byte count from a diskutil size line, or None when it gives none.

	>>> parse_bytes_from_diskutil_size('500.3 GB (500277792768 Bytes) (exactly 977105064 512-Byte-Units)')
	500277792768
	>>> parse_bytes_from_diskutil_size('0 B (0 Bytes) (exactly 0 512-Byte-Units)')
	0
	>>> parse_bytes_from_diskutil_size('') is None, parse_bytes_from_diskutil_size('no bytes here') is None
	(True, True)
	"""
	match = re.search(r"\((\d+)\s+Bytes\)", value or "")
	return int(match.group(1)) if match else None

def get_macos_diskutil_info(timeout=0, unanswered=None):
	"""
	Build map: /dev/diskXsY -> info from `diskutil info -all`.
	Only used on macOS. timeout: seconds without output before diskutil is stopped (0: no limit).
	unanswered: a dict that gets 'diskutil': its return code when it did not answer in full (124: the timeout stopped
	it; 127: not found; any other: it failed). What it printed is still read, but it may end in the middle of a device.
	"""
	if not IS_DARWIN:
		return {}
	info_map = {}
	task = multiCMD.run_command(f"{DISKUTIL_PATH} info -all", timeout=timeout, quiet=True, return_object=True, use_sudo=False)
	if task.returncode != 0 and unanswered is not None:
		unanswered['diskutil'] = task.returncode
	# Blank lines split one device's sections and lines of stars split devices: a device ends where the next one's
	# Device Node starts. "Not applicable (no file system)" and the like are no value, except an empty slot's size,
	# which is 0 as in 1.62 (a zero-size device, hidden by default).
	devices = []
	for line in task.stdout:
		if ":" not in line:
			continue
		key, value = (part.strip() for part in line.split(":", 1))
		if key == "Device Node":
			devices.append({})
		if devices:
			if not value.startswith("Not applicable"):
				devices[-1][key] = value
			elif key == "Disk Size" and "(no media)" in value:
				devices[-1][key] = "0 B (0 Bytes)"
	for current in devices:
		devnode = current.get("Device Node")
		if not devnode:
			continue
		# None: diskutil gave this device no size (0 is a size it gave). Disk Size first; Volume Total Space only when
		# there is no Disk Size (kept from 1.38 for an older macOS; macOS 26 prints no such line).
		size_bytes = None
		for size_key in ("Disk Size", "Volume Total Space"):
			value = parse_bytes_from_diskutil_size(current.get(size_key))
			if size_bytes is None:
				size_bytes = value
		# (total, free) bytes of the volume (of its container on APFS, as statvfs counts), None where diskutil gives none
		space = tuple(parse_bytes_from_diskutil_size(current.get(f"Container {part} Space") or current.get(f"Volume {part} Space"))
			for part in ("Total", "Free"))
		# Nobody can write to it (a compressed .dmg, a locked card). An APFS snapshot (the system volume's, disk3s1s1) says so of
		# itself, on a container that is written to.
		read_only = (current.get("Media Read-Only") or current.get("Read-Only Media")) == "Yes" and not re.search(r"s\d+s\d+$", devnode)
		model = current.get("Device / Media Name") or current.get("Media Name") or ""
		serial = current.get("Serial Number") or ""
		# Type (Bundle) is the word mount prints (apfs, msdos, exfat, hfs), so a mounted and an unmounted volume read
		# alike; File System Personality (APFS, MS-DOS FAT32) only where it is missing.
		fstype = current.get("Type (Bundle)") or current.get("File System Personality") or ""
		label = current.get("Volume Name") or ""
		uuid = (
			current.get("Volume UUID")
			or current.get("Disk / Partition UUID")
			or current.get("APFS Volume Disk (Role)")
			or ""
		)
		solid_state = (current.get("Solid State") or "").lower()
		if solid_state == "yes":
			discard = "Yes"
		elif solid_state == "no":
			discard = "No"
		else:
			discard = "N/A"
		info_map[devnode] = {
			"SIZE_BYTES": size_bytes,
			"SPACE": None if None in space else space,
			"READ_ONLY": read_only,
			"FSTYPE": fstype,
			"UUID": uuid,
			"LABEL": label,
			"MODEL": model,
			"SERIAL": serial,
			"DISCARD": discard,
		}
	return info_map

# mountpoint -> the done lock of a thread still blocked in os.statvfs from an earlier call (held until it returns).
_HUNG_STATVFS = {}
# Floor on the statvfs wait, so healthy mounts still get answered after a stuck
# smartctl has used up the refresh deadline. Measured 2026-11-14 in Docker on a 32-core
# host at load 210 to 226: 120,000 healthy statvfs calls through _statvfs_with_timeout
# (thread start and wait included; /, tmpfs, /proc; Python 3.6, 3.11, 3.14) took
# p99.9 11 to 14 ms and at most 119 ms, so 0.5 s leaves 4x room over the slowest. Each
# mount first found hung after the deadline adds this much to that refresh (one already
# known to hang adds nothing). Network mounts add their round trip (not measured here).
STATVFS_MIN_WAIT = 0.5

class CoveredMount(OSError):
	"""The mount's path does not lead to it: another filesystem is mounted over it or over a folder above it (covered_mounts),
	or it was unmounted since the mounts were read (_statvfs)."""

def _statvfs(mountpoint, dev, whole=False):
	"""os.statvfs of the filesystem of device number dev (None: whichever is there). It goes by the path, where another
	filesystem answers, or nothing is, once it was unmounted or mounted over since the mounts were read: CoveredMount then.
	whole: macos_whole_counts."""
	try:
		st = os.statvfs(mountpoint)
		if dev is None or os.stat(mountpoint).st_dev == dev:
			return macos_whole_counts(mountpoint, st) if whole else st
	except FileNotFoundError:
		if dev is None:
			raise
	raise CoveredMount(f"another filesystem, or nothing, is at {mountpoint!r}")

def _statvfs_with_timeout(mountpoint, timeout, dev=None, whole=False):
	"""_statvfs that gives up after `timeout` seconds (dead NFS/CIFS server).

	Returns None on timeout. The blocked thread can't be cancelled, so it is
	remembered and later calls for that mountpoint return None right away
	instead of piling up another stuck thread every watch refresh. An error
	os.statvfs answers with (EIO, a directory this user cannot search) is
	raised, in the caller's thread.

	The thread is started by one C call, _thread.start_new_thread, and waited for on a bare lock it releases, so
	the main thread takes no lock of threading's: a Ctrl-C that lands in threading.Thread.start() can leave its
	_active_limbo_lock held, and on Python 3.6 the exit then waits for it for good (multiCMD 1.60's fix).
	"""
	hung = _HUNG_STATVFS.get(mountpoint)
	if hung is not None:
		if hung.locked():
			return None
		del _HUNG_STATVFS[mountpoint]
	result = {}
	done = _thread.allocate_lock()
	done.acquire()
	def run():
		try:
			result['st'] = _statvfs(mountpoint, dev, whole)
		except Exception as e:
			result['error'] = e
		finally:
			done.release()
	_thread.start_new_thread(run, ())
	if not done.acquire(True, timeout):
		_HUNG_STATVFS[mountpoint] = done
		return None
	if 'error' in result:
		raise result['error']
	return result['st']

def get_statvfs_use_size(mountpoint, timeout=None, dev=None, whole=False, inodes=None):
	"""Return (total_bytes, used_bytes, avail_bytes) like GNU df, or None if
	statvfs did not answer within `timeout` seconds (None = wait forever).
	An error statvfs answers with (EIO, a dead FUSE mount, a directory this user cannot search) is raised: it is
	no size of 0. So is one where the filesystem at mountpoint is not dev's (_statvfs).

	used = (f_blocks - f_bfree) * frsize  — actual allocated blocks, not counting
	root-reserved space as used. avail = f_bavail * frsize (space non-root can use).
	FSUSE% should be used / (used + avail), matching df Use%.
	whole: on macOS, count volumes of 2^32 blocks or more in full (macos_whole_counts), where diskutil's figures, which
	macos_use_size takes, are not there.
	inodes: a list that gets the inodes used and those free, where the filesystem counts them: not btrfs, FAT or exFAT (0 of 0),
	nor one that says more are free than there are (WSL's /mnt/c), nor Ceph, whose 2^64-1 free ones are -1 here: Python reads each count
	as a signed number.
	"""
	if timeout is None:
		st = _statvfs(mountpoint, dev, whole)
	else:
		st = _statvfs_with_timeout(mountpoint, timeout, dev, whole)
		if st is None:
			return None
	block_size = st.f_frsize if st.f_frsize > 0 else st.f_bsize
	total = st.f_blocks * block_size
	avail = st.f_bavail * block_size
	used = (st.f_blocks - st.f_bfree) * block_size
	if inodes is not None and st.f_files > 0 and 0 <= st.f_ffree <= st.f_files:
		inodes.extend((st.f_files - st.f_ffree, st.f_ffree))
	return total, used, avail

def macos_use_size(usage, space):
	"""usage (get_statvfs_use_size's), or the same from space, diskutil's (total, free) bytes of the volume, where statvfs's
	total is short of it by 2^32 blocks, or a multiple of that: macOS's statvfs counts blocks in 32 bits, so a volume over
	16 TiB at 4 KiB a block reads 16 TiB less (measured on macOS 26 with its Python 3.9.6: an empty one of 20 TiB read 4 TiB,
	94% used). Short by any other figure is no such count: diskutil's is the whole container's, and a volume can have a quota.

	>>> macos_use_size((1000, 350, 650), (1000, 650)), macos_use_size((1000, 350, 650), None)
	((1000, 350, 650), (1000, 350, 650))
	>>> macos_use_size((1000, 350, 600), (1000, 650))  # the same total: statvfs's, which leaves out what only root may write
	(1000, 350, 600)
	>>> macos_use_size((4397836754944, 4098847424512, 298989330432), (21990022799360, 21987870756864))
	(21990022799360, 2152042496, 21987870756864)
	>>> macos_use_size((10 ** 12, 10 ** 12, 0), (4 * 10 ** 12, 3 * 10 ** 12))  # a quota of 1 TB in a container of 4, used up
	(1000000000000, 1000000000000, 0)
	"""
	if space and space[0] > usage[0] and (space[0] - usage[0]) % (2 ** 32 * 512) == 0:  # (512 bytes: the smallest block)
		total, free = space
		return total, total - free, free
	return usage

def macos_whole_counts(mountpoint, st):
	"""st, os.statvfs's answer on macOS, with its counts of blocks whole. macOS's statvfs(3) asks statfs(2), which counts in 64
	bits, and keeps 32 of them (Apple's Libc, emulated/statvfs.c). statfs is asked itself here, as os.statvfs does from Python 3.13
	on (gh-87804), and believed where it agrees in what statvfs keeps. Else st as it is (a Python without ctypes)."""
	try:
		import ctypes
		import struct
		libc = ctypes.CDLL(None)
		# on x86-64 the plain name is an older call's, with another struct
		statfs = getattr(libc, 'statfs$INODE64', None) or libc.statfs
		answer = ctypes.create_string_buffer(4096)  # struct statfs of sys/mount.h: 2168 bytes
		if statfs(os.fsencode(mountpoint), answer) == 0:
			# uint32_t f_bsize, int32_t f_iosize, uint64_t f_blocks, f_bfree, f_bavail, ...
			block_size, _io_size, blocks, free, avail = struct.unpack_from('=IiQQQ', answer)
			if block_size == st.f_frsize and blocks % 2 ** 32 == st.f_blocks % 2 ** 32:
				fields = list(st)
				fields[2:5] = blocks, free, avail
				return os.statvfs_result(fields)
	except Exception as e:
		debug_exc('statfs', e)
	return st

def read_discard_support(sysfs_block_path):
	if not sysfs_block_path or not os.path.isdir(sysfs_block_path):
		return 'N/A'
	dmbytes = read_int(os.path.join(sysfs_block_path, "queue", "discard_max_bytes"))
	return 'Yes' if dmbytes > 0 else 'No'

def get_real_sysfs_device_path(sysfs_block_path):
	"""
	Return the sysfs 'device' directory for this block node (resolves partition
	to its parent device as well).
	"""
	dev_link = os.path.join(sysfs_block_path, "device")
	try:
		return os.path.realpath(dev_link)
	except Exception:
		return dev_link

def read_model_and_serial(sysfs_block_path):
	if not sysfs_block_path or not os.path.isdir(sysfs_block_path):
		return '', ''
	device_path = get_real_sysfs_device_path(sysfs_block_path)
	model = read_text(os.path.join(device_path, "model"))
	serial = read_text(os.path.join(device_path, "serial"))
	if serial is None:
		serial = read_text(os.path.join(device_path, "wwid"))
	if model:
		model = " ".join(model.split())
	else:
		model = ''
	if serial:
		serial = " ".join(serial.split())
	else:
		serial = ''
	return model, serial

def read_size(sysfs_block_path):
	"""Bytes from sysfs (the kernel counts 512-byte sectors), or None when they cannot be read (a device that vanished
	after the listing): not read is not a size of 0."""
	if not sysfs_block_path or not os.path.isdir(sysfs_block_path):
		return None
	try:
		return int(read_text(os.path.join(sysfs_block_path, "size"))) * 512
	except (TypeError, ValueError):
		return None

# DEV: the device number (st_dev) of a filesystem that the kernel says a disk holds, else None: a network or memory
# filesystem, btrfs (its numbers are its own), and any on macOS, whose mount does not say. READ_ONLY: the filesystem itself is
# (not only this mount of it), as an image always is. COVERED: its mount point does not lead to it (covered_mounts; Linux only).
MountEntry = namedtuple("MountEntry", ["MOUNTPOINT", "FSTYPE", "DEV", "READ_ONLY", "COVERED"])
MountEntry.__new__.__defaults__ = (False, False)

def parse_mountinfo_line(line):
	"""Parse one /proc/self/mountinfo line into (device, MountEntry). The device is the one the kernel has under the line's
	device number, and the source's name only where the number is no disk's: major 0 (btrfs has numbers of its own, as NFS
	and tmpfs do), or a disk that has left the system (lost_disks). The name alone can be one no device has: a kernel that
	mounts its root itself writes /dev/root. A FUSE mount's is what its maker called it (user_id), so one under /dev means a device
	where root or this user made the mount.

	>>> dev, ent = parse_mountinfo_line('998 997 0:34 /root / rw,relatime - btrfs /dev/sda3 rw')
	>>> dev, ent.MOUNTPOINT, ent.FSTYPE, ent.DEV
	('/dev/sda3', '/', 'btrfs', None)
	>>> parse_mountinfo_line('99 98 0:50 / /home/a/b rw - fuse.x /dev/sda3 rw,user_id=%d,group_id=0' % (os.getuid() + 1))[0]
	'fuse.x#/dev/sda3'
	>>> parse_mountinfo_line('85 40 8:17 / /data rw - xfs /dev/sdb1 rw')[1].DEV == os.makedev(8, 17)
	True
	>>> parse_mountinfo_line('too short') is None
	True
	"""
	# split on ' ' only: the kernel escapes space, tab, newline and backslash, so split() would also cut a mount point at U+00A0
	parts = line.rstrip('\n').split(' ')
	if len(parts) < 10:
		return None
	try:
		dash_idx = parts.index('-')
	except ValueError:
		return None
	if dash_idx < 6 or dash_idx + 2 >= len(parts):
		return None
	number, mount_point, fstype = parts[2], _decode_proc_path(parts[4]), parts[dash_idx + 1]
	major, minor = (int(part) for part in number.split(':'))
	by_number = os.path.join(SYS_DEV_BLOCK, number)
	source = _decode_proc_path(parts[dash_idx + 2])
	maker = re.search(r',user_id=(\d+)', parts[-1]) if fstype.startswith('fuse') and not major else None
	if major and os.path.exists(by_number):
		device_name = '/dev/' + os.path.basename(os.path.realpath(by_number))
	elif maker and source.startswith('/dev/') and int(maker.group(1)) not in (0, os.getuid()):
		device_name = f'{fstype}#{source}'
	else:
		device_name = _real_device(source)
	return device_name, MountEntry(mount_point, fstype, os.makedev(major, minor) if major else None, parts[-1].split(',')[0] == 'ro')

def covered_mounts(lines):
	"""The ids of the mounts, of the lines of /proc/self/mountinfo, that their own mount point does not lead to: another one is
	mounted over them, or over a folder above them. An autofs that waits to be asked counts as any other.

	The kernel walks a path folder by folder, and goes on in what is mounted on each. So a mount is reached where its parent is,
	where the parent has no other mount on a folder on the way, and where nothing is mounted on the mount itself. What is mounted
	over / is never reached, and covers nothing: a path starts at the root, and looks at no mount there. CentOS 7's kernel can have two
	at one place (one that propagates under another): a path reaches the first.

	>>> root, data, below, over = '20 1 8:1 / / rw', '21 20 8:2 / /a rw', '22 21 8:3 / /a/b rw', '23 20 8:4 / /c/d rw'
	>>> covered_mounts([root, data, below, over])
	set()
	>>> sorted(covered_mounts([root, data, below, over, '24 21 0:9 / /a rw', '25 20 0:9 / /c rw']))  # over /a, and over /c
	['21', '22', '23']
	>>> sorted(covered_mounts([root, data, '26 20 0:9 / /a rw', '27 26 8:3 / /a/b rw']))  # two at /a, and one on the second
	['26', '27']
	"""
	mounts = {}
	for line in lines:
		mount, parent, _number, _root, point = (line.split(' ', 5) + [''] * 5)[:5]
		mounts[mount] = (None if parent == mount else parent, point)  # (the first root of all is its own parent)
	places = {place: mount for mount, place in reversed(list(mounts.items()))}  # (the first at each)
	# Those below another mount of the same parent: sorted, they follow it. (No look at each folder on the way: the kernel sets no
	# limit to a path here, and one 100,000 folders deep took 17 s.)
	below, top = set(), ('', '')
	for place in sorted((parent, point + '/') for parent, point in places if parent):
		if place[0] == top[0] and place[1].startswith(top[1]):
			below.add(place)
		else:
			top = place
	reached = {}
	for mount in mounts:
		# up to one that is known, or to the root, whose parent is not listed; then down again (no recursion: mounts can be
		# stacked by the thousand)
		chain = []
		while mount in mounts and mount not in reached:
			chain.append(mount)
			reached[mount] = False
			mount = mounts[mount][0]
		way = reached.get(mount, True)
		for mount in reversed(chain):
			parent, point = mounts[mount]
			way = parent not in mounts if point == '/' else way and (parent, point + '/') not in below and places[parent, point] == mount
			reached[mount] = way
	return {mount for mount, (parent, point) in mounts.items() if not reached[mount] or (point != '/' and (mount, point) in places)}

def btrfs_filesystems():
	"""(devices, missing) for each mounted btrfs, also one mounted in another namespace only, as sysfs has them. devices: {name:
	whether it is there}, False for one that left the system while the filesystem was using it, whose link leads nowhere.
	missing: True for a filesystem that runs without one of its devices (mount -o degraded), which has no name any more; Linux 5.6
	and later tell."""
	filesystems = []
	try:
		folders = [os.path.join(SYS_FS_BTRFS, name) for name in os.listdir(SYS_FS_BTRFS)]
	except OSError:
		return filesystems
	for folder in folders:
		links, infos = os.path.join(folder, 'devices'), os.path.join(folder, 'devinfo')
		try:
			devices = {name: os.path.exists(os.path.join(links, name)) for name in os.listdir(links)}
			ids = os.listdir(infos) if os.path.isdir(infos) else []
		except OSError:
			continue  # not a filesystem's (features), or unmounted since
		if devices:
			filesystems.append((devices, any(read_int(os.path.join(infos, name, 'missing')) for name in ids)))
	return filesystems

def place_btrfs(mount_table):
	"""Set right in mount_table (parseMount) what a btrfs's line does not say, as its number is no disk's and its source is one
	name: that name may be no device's (/dev/root, which a kernel that mounts its root itself writes; the host's /dev/mapper
	name in a container), and it stands for every disk of the filesystem.
	- The mounts under such a name go to a device of the btrfs that no mount names, where there is one of each: with more,
	  nothing says which is whose.
	- A disk that has left the system gets the mounts of its filesystem, so it has a row (lost_disks)."""
	filesystems = [devices for devices, _missing in btrfs_filesystems()]
	names = {name for devices in filesystems for name in devices}
	nameless = [source for source, entries in mount_table.items() if entries[0].FSTYPE == 'btrfs' and os.path.basename(source) not in names
		and not os.path.exists(os.path.join('/sys/class/block', os.path.basename(source)))]
	unnamed = [devices for devices in filesystems if not any('/dev/' + name in mount_table for name in devices)]
	if len(nameless) == len(unnamed) == 1:
		device = min(unnamed[0], key=lambda name: (not unnamed[0][name], natural_sort_key(name)))
		mount_table['/dev/' + device] = mount_table.pop(nameless[0])
	for devices in filesystems:
		mounted = ['/dev/' + name for name in devices if '/dev/' + name in mount_table]
		for name, there in devices.items():
			if mounted and not there and '/dev/' + name not in mounted:
				mount_table['/dev/' + name] = mount_table[mounted[0]]

def lost_disks(mount_table, block_devices):
	"""{device: what SMART says of it} for each device that a disk is gone from. UNKNOWN: a disk left the system while the device was
	using it (a dead NVMe controller, a drive its HBA dropped, a pulled USB disk):
	- A device of mount_table (parseMount) that the kernel says a disk holds, and that neither sysfs (block_devices:
	  get_blocks) nor /dev has. Not one with a /dev node that sysfs does not list (GPFS's), nor one whose source is not
	  directly in /dev (/dev/mapper's devices stay while they are mounted), nor btrfs's /dev/root (see place_btrfs).
	- A device-mapper or md device (LVM, LUKS, RAID) on such a disk: it stays, and so does its link to the disk in
	  /sys/class/block/<device>/slaves, which then leads nowhere.
	- A multipath disk with no path left: multipathd cannot remove it while it is in use, and loads it anew with none, so
	  its `slaves` is empty; its dm/uuid begins with mpath- (measured on kernels 3.10 and 6.1).
	DEGRADED: it runs without one of its disks, and the kernel says so. A redundant md array, whichever way the disk went (it failed,
	it was not there at the start, mdadm's udev rule took it out as it left), until a new one is rebuilt; and a btrfs of
	mount_table that is mounted without one of its devices.
	A device that holds one of these through others reads as it does, DEGRADED first.
	Empty where sysfs lists no device at all (a container without it): it was not asked, so it did not say that one is gone."""
	if not block_devices:
		return {}
	lost = {device: 'UNKNOWN' for device, entries in mount_table.items()
		if any(entry.DEV is not None or (entry.FSTYPE == 'btrfs' and device != '/dev/root') for entry in entries)
		and os.path.dirname(device) == '/dev' and device not in block_devices and not os.path.exists(device)}
	@functools.lru_cache(maxsize=None)  # each device once: with 50 volumes over 200 LUNs of 4 paths each refresh took 4 s without it
	def state(device):
		disk = get_partition_parent_name(device) or device  # a partition (md0p1) has no slaves of its own
		sysfs = os.path.join('/sys/class/block', os.path.basename(disk))
		if read_int(os.path.join(sysfs, 'md', 'degraded')) > 0:  # how many it lacks; no such file: not redundant, or no array
			return 'DEGRADED'
		slaves = os.path.join(sysfs, 'slaves')
		try:
			states = [state('/dev/' + name) if os.path.exists(os.path.join(slaves, name)) else 'UNKNOWN' for name in os.listdir(slaves)]
		except OSError:
			return ''  # macOS
		if not states and (read_text(os.path.join(sysfs, 'dm', 'uuid')) or '').startswith('mpath-'):
			return 'UNKNOWN'  # a multipath disk with no path left
		return min(filter(None, states), default='')  # DEGRADED sorts first
	lost.update((device, state(device)) for device in block_devices if state(device))
	for devices, missing in btrfs_filesystems():
		if missing:
			for device in ('/dev/' + name for name in devices):
				if device in mount_table:
					lost.setdefault(device, 'DEGRADED')
	return lost

def ext4_errors():
	"""{device: 'FS ERRORS'} for each mounted ext4 (and ext2 and ext3, where the ext4 driver mounts them) in which the kernel has
	found an error since its last e2fsck. The count is kept on the disk, so it outlives a reboot and a new mount, and a whole e2fsck
	sets it to 0. Nothing else says it on every kernel: after an error an ext4 goes on, or takes no more writes (errors=remount-ro, a
	journal that could not be written), and then its mount still says rw, its own options too on newer kernels."""
	try:
		names = os.listdir(SYS_FS_EXT4)
	except OSError:
		return {}  # no ext4 is mounted, or macOS
	return {'/dev/' + name: 'FS ERRORS' for name in names if read_int(os.path.join(SYS_FS_EXT4, name, 'errors_count')) > 0}

def _real_device(source):
	"""A mount source under /dev with its symlinks resolved (/dev/mapper/vg-lv to /dev/dm-0); any other source as it
	is: realpath would read the SMB share //server/share as the path /server/share.

	>>> _real_device('//user@server/My Share'), _real_device('server:/export')
	('//user@server/My Share', 'server:/export')
	"""
	return os.path.realpath(source) if source.startswith('/dev/') else source

def parse_darwin_mount_line(line):
	"""Parse one macOS mount(8) output line, `SOURCE on MOUNTPOINT (OPTIONS)`, into (device, MountEntry). The source
	runs to the first " on /" (a mount point is absolute), the options are in the last parentheses, and the mount
	point is what lies between, so either may hold spaces, and the mount point " (".

	>>> dev, ent = parse_darwin_mount_line('/dev/disk3s1 on / (apfs, local, journaled)')
	>>> ent.MOUNTPOINT, ent.FSTYPE
	('/', 'apfs')
	>>> parse_darwin_mount_line('//me@nas/My Share on /Volumes/My Share (smbfs, nodev, nosuid, mounted by me)')[0]
	'//me@nas/My Share'
	>>> parse_darwin_mount_line('/dev/disk4s1 on /Volumes/Backup (old) (msdos, local)')[1].MOUNTPOINT
	'/Volumes/Backup (old)'
	>>> parse_darwin_mount_line('//me@nas/Music on NAS on /Volumes/Music (smbfs, nodev)')[0]
	'//me@nas/Music on NAS'
	>>> parse_darwin_mount_line('not a mount line') is None
	True
	"""
	match = re.match(r"^(.+?)\s+on\s+(/.*)\s+\(([^()]*)\)$", line)
	if not match:
		return None
	device_name = _real_device(match.group(1))
	# the filesystem type is the first of the options
	options = [option.strip() for option in match.group(3).split(",")]
	return device_name, MountEntry(match.group(2), options[0], None, "read-only" in options)

def parseMount(timeout=0, unanswered=None):
	"""Map device -> [MountEntry]. timeout: seconds macOS's `mount` may go without output (0: no limit).
	unanswered: a dict that gets 'mount' when the mounts could not be read in full: macOS's `mount`'s return code (124:
	the timeout stopped it; 127: not found; any other: it failed), or None on Linux, where /proc/self/mountinfo could not
	be read. What was read is still used."""
	mount_table = defaultdict(list)
	def add(parsed, covered=False):
		# Skip autofs triggers: stat-ing them mounts the target (df skips them
		# too); the real filesystem shows up as its own entry once mounted.
		if parsed and parsed[1].FSTYPE != 'autofs':
			device_name, entry = parsed
			mount_table[device_name].append(entry._replace(COVERED=covered))
	if IS_DARWIN:
		task = multiCMD.run_command(MOUNT_PATH, timeout=timeout, quiet=True, return_object=True, use_sudo=False)
		if task.returncode != 0 and unanswered is not None:
			unanswered['mount'] = task.returncode
		for line in task.stdout:
			add(parse_darwin_mount_line(line))
		return mount_table
	try:
		# As os.fsdecode reads a path: a mount point with bytes that are not UTF-8 (or not ASCII, Python 3.6 in the C
		# locale) reaches statvfs as the same bytes. 1.63 dropped them, and its statvfs failed (FSUSE% ERROR).
		# newline: a carriage return in a mount point, which the kernel does not escape, ends no line.
		with open(MOUNTINFO_PATH, 'r', encoding=sys.getfilesystemencoding(), errors='surrogateescape', newline='\n') as f:
			lines = f.readlines()
		covered = covered_mounts(lines)
		for line in lines:
			add(parse_mountinfo_line(line), line.split(' ', 1)[0] in covered)
	except Exception as e:
		debug_exc('parseMount', e)
		if unanswered is not None:
			unanswered['mount'] = None
	place_btrfs(mount_table)
	return mount_table

def get_blocks():
	if IS_DARWIN:
		# On macOS, enumerate /dev/diskN, slices (diskNsM) and APFS snapshot
		# nodes (diskNsMsK — the sealed system volume mounted at / on 11+).
		block_devices = []
		try:
			for entry in os.listdir("/dev"):
				if re.match(r"^disk\d+(s\d+)*$", entry):
					block_devices.append(f"/dev/{entry}")
		except Exception:
			pass
		return sorted(block_devices)
	# Linux: the entries in /sys/class/block that have a device number (`dev`), as lsblk lists them: a hidden NVMe
	# multipath path node (nvme3c3n1) has none, no /dev node, and its namespace (nvme3n1) is the same disk.
	block_devices = []
	try:
		for entry in os.listdir("/sys/class/block"):
			if os.path.isfile(os.path.join("/sys/class/block", entry, "dev")):
				block_devices.append(f'/dev/{entry}')
	except Exception as e:
		debug_exc('get_blocks linux', e)
	return block_devices

def is_block_device(devpath):
	try:
		# Only a name under /dev/ is asked about: -P hands in every mount source (a share, a word, a path), and stat() of
		# one can hang here, in the main thread, on a server that does not answer.
		return devpath.startswith('/dev/') and stat.S_ISBLK(os.stat(devpath).st_mode)
	except Exception:
		return False

def get_mapper_path(device_name):
	"""Map /dev/dm-N to its /dev/mapper/<name> alias (e.g. pve-root); other
	devices, and other mount sources (nas:/vol/dm-0), are returned unchanged."""
	if IS_DARWIN or not device_name.startswith('/dev/dm-'):
		return device_name
	dm_name = read_text(os.path.join('/sys/class/block', os.path.basename(device_name), 'dm', 'name'))
	return '/dev/mapper/' + dm_name if dm_name else device_name

def display_device_name(device_path, full):
	"""Shown NAME: the full path with -R/--full, else without the /dev(/mapper)/ prefix.

	>>> display_device_name('/dev/mapper/pve-root', False)
	'pve-root'
	>>> display_device_name('/dev/sda1', False)
	'sda1'
	>>> display_device_name('/dev/sda1', True)
	'/dev/sda1'
	"""
	if full:
		return device_path
	for prefix in ('/dev/mapper/', '/dev/'):
		if device_path.startswith(prefix):
			return device_path[len(prefix):]
	return device_path

def device_names(device):
	"""The names -D matches a pattern against: the device path, the /dev/mapper/ path of a device-mapper device, and
	each without its /dev(/mapper)/ prefix (the kernel name sda1 or dm-0, and the mapper name pve-root, which NAME
	shows). 1.65 matched only the paths.

	>>> device_names('/dev/sda1')
	['/dev/sda1', 'sda1']
	>>> device_names('server:/export')
	['server:/export']
	"""
	names = []
	for path in (device, get_mapper_path(device)):
		for name in (path, display_device_name(path, False)):
			if name not in names:
				names.append(name)
	return names

def has_sysfs_device(disk):
	"""True if the disk is backed by real hardware (sysfs 'device' link) that has SMART.

	loop, dm, md, zram and nbd devices have no such link and no SMART data. A CD or DVD drive (SCSI device type 5) has the link and
	no SMART: smartctl has no verdict for one, and the kernel lists it with a size of 1 GiB while it is empty.
	"""
	device = os.path.join('/sys/class/block', os.path.basename(disk), 'device')
	return os.path.exists(device) and read_text(os.path.join(device, 'type')) != '5'

def has_smart(parent_name):
	"""True if SMART should be readable for this disk: a hardware-backed disk
	on Linux, any disk on macOS. A blank SMART value on such a disk would mean
	"not checked", so it is shown as NO SMARTCTL / UNKNOWN instead."""
	return bool(parent_name) and (IS_DARWIN or has_sysfs_device(parent_name))

def is_squashfs_loop(device_name, fstype):
	"""True for a squashfs image on a loop device (snaps, AppImages): read-only
	and always 100% full, so it is hidden unless --show_squashfs.

	>>> is_squashfs_loop('/dev/loop0', 'squashfs')
	True
	>>> is_squashfs_loop('/dev/loop1', 'ext4'), is_squashfs_loop('/dev/sdb1', 'squashfs')
	(False, False)
	"""
	return fstype == 'squashfs' and os.path.basename(device_name).startswith('loop')

def get_partition_parent_name(name):
	if not name:
		return None
	name = os.path.basename(name)
	if IS_DARWIN:
		match = re.match(r"^(disk\d+)(s\d+)+$", name)
		if match:
			parent = os.path.join("/dev", match.group(1))
			return parent if is_block_device(parent) else None
		dev = os.path.join("/dev", name)
		return dev if is_block_device(dev) else None
	sysfs_block_path = os.path.realpath(os.path.join('/sys/class/block', name))
	if not sysfs_block_path or not os.path.isdir(sysfs_block_path):
		return None
	part_file = os.path.join(sysfs_block_path, "partition")
	if not os.path.exists(part_file):
		return os.path.join('/dev', name) if is_block_device(os.path.join('/dev', name)) else None
	parent = os.path.basename(os.path.dirname(sysfs_block_path))
	return os.path.join('/dev', parent) if parent and parent != name else None

# Kernel block layer always reports /sys/block/*/stat sector counts in 512-byte
# units, regardless of queue/hw_sector_size or logical_block_size.
STAT_SECTOR_BYTES = 512

def get_read_write_rate_throughput_iter(sysfs_block_path):
	"""Yield (read_Bps, write_Bps) samples for a block device, (None, None) for one that could not be read: macOS,
	which has no per-device throughput to read, a device gone from sysfs, an unreadable or short stat, and a partition of an
	NVMe disk under the kernel's own multipath: the kernel counts only the whole disk's I/O there, and its partitions' stat
	stays all zeros, which is not idle.

	The first sample read is a lifetime busy-time average: total bytes transferred
	divided by time spent doing I/O since boot (from the stat time fields).
	That gives an immediate non-zero estimate without waiting for a poll interval.
	A direction that moved bytes in 0 ms of counted time has no rate: None, not 0.

	Later samples are interval rates: delta bytes / wall-clock elapsed since the
	previous sample read (used by watch mode after the first refresh). A counter below
	the previous sample's was reset in between (see _interval_rate): None for that interval.
	"""
	if IS_DARWIN or not sysfs_block_path or not os.path.isdir(sysfs_block_path):
		while True:
			yield None, None
	rx_path = os.path.join(sysfs_block_path, "stat")
	nvme_multipath = '/nvme-subsystem/' in os.path.realpath(sysfs_block_path)
	previous = None  # (time, bytes read, bytes written) of the last sample read
	while True:
		try:
			with open(rx_path, "r", encoding="utf-8", errors="ignore") as f:
				# fields: https://www.kernel.org/doc/html/latest/block/stat.html
				# 2 - sectors read, 3 - time spent reading (ms), 6 - sectors written, 7 - time spent writing (ms)
				fields = [int(x) for x in f.read().split()[:8]]
			now = time.monotonic()
			bytes_read, bytes_written = fields[2] * STAT_SECTOR_BYTES, fields[6] * STAT_SECTOR_BYTES
			read_time, write_time = fields[3] / 1000.0, fields[7] / 1000.0
		except (OSError, ValueError, IndexError) as e:
			debug_exc('throughput', e)
			yield None, None
			continue
		if nvme_multipath and not any(fields):
			yield None, None
			continue
		if previous is None:
			read_throughput = int(bytes_read / read_time) if read_time > 0 else (None if bytes_read else 0)
			write_throughput = int(bytes_written / write_time) if write_time > 0 else (None if bytes_written else 0)
		else:
			elapsed_time = now - previous[0]
			read_throughput = _interval_rate(bytes_read - previous[1], elapsed_time)
			write_throughput = _interval_rate(bytes_written - previous[2], elapsed_time)
		previous = (now, bytes_read, bytes_written)
		yield read_throughput, write_throughput

def _interval_rate(delta_bytes, elapsed_time):
	"""Bytes per second over one interval, or None when the counter went back: it was reset in between (the device
	removed and added again under its name, a counter that wrapped), so what the interval moved is not known.

	>>> _interval_rate(2048, 2.0), _interval_rate(0, 2.0), _interval_rate(-512, 2.0)
	(1024, 0, None)
	"""
	if delta_bytes < 0:
		return None
	return int(delta_bytes / elapsed_time) if elapsed_time > 0 else 0

def natural_sort_key(text):
	"""Sort key that orders embedded numbers numerically.

	>>> sorted(['sda10', 'sda2', 'sda1'], key=natural_sort_key)
	['sda1', 'sda2', 'sda10']
	"""
	# re.split with a capture group alternates text/number, so positions line up.
	return [int(part) if i % 2 else part for i, part in enumerate(re.split(r'(\d+)', text))]

def _remaining(deadline):
	"""Seconds left until a time.monotonic() deadline (None = no deadline)."""
	if deadline is None:
		return None
	return max(0.0, deadline - time.monotonic())

def _boot_seconds():
	"""Seconds since boot, the clock /proc/<pid>/stat starttime counts from.
	Not /proc/uptime: lxcfs shows a container's own uptime there. 7 is CLOCK_BOOTTIME on Linux (Python 3.6 lacks the name)."""
	return time.clock_gettime(getattr(time, 'CLOCK_BOOTTIME', 7))

def find_stuck_smartctl(older_than, proc='/proc'):
	"""Set of disks (real paths) that already have a smartctl of root's or of this
	user's own running for more than `older_than` seconds, from an earlier refresh,
	run, cron or other tool, under sudo (which makes it root's) or not.

	On a dying disk smartctl sits in uninterruptible I/O and can't be killed, so
	starting another one only adds to the pile. Linux only: no /proc, empty set.
	Only such a smartctl's cmdline is read (and that of a process of theirs whose
	comm is a number, see below): reading another process's can block on its memory
	(swap on a dead disk, a wedged mm lock); stat and status touch none. A scan that cannot
	list /proc (out of descriptors) finds none, and --debug says so; a process it
	cannot read (gone, or out of descriptors) is skipped alone, with no line, so
	that scan is partial. A disk it missed gets a smartctl, whose own answer is
	its cell.
	"""
	stuck = set()
	try:
		pids = [p for p in os.listdir(proc) if p.isdigit()]
		boot = _boot_seconds()
		clk_tck = os.sysconf('SC_CLK_TCK')
	except FileNotFoundError:
		return stuck  # no /proc (macOS)
	except (AttributeError, OSError, ValueError) as e:
		debug_exc('find_stuck_smartctl', e)
		return stuck
	for pid in pids:
		try:
			stat = read_text(os.path.join(proc, pid, 'stat'))
			# comm (field 2, the executable's basename) may hold spaces and parentheses:
			# it runs to the last ')', and the numbered fields follow it.
			comm = stat[stat.index('(') + 1:stat.rindex(')')]
			# sudo runs a command pinned by digest through its file descriptor (fexecve):
			# before Linux 6.14 its comm is then that number, so argv[0] tells.
			# smartctl.* too: what a wrapper execs under the name smartctl (Debian's
			# diversion runs smartctl.distrib, whose comm is cut to smartctl.distri), told from a
			# script such as smartctl.sh by argv[0], which is that one's interpreter.
			if comm.split('.')[0] != 'smartctl' and not comm.isdigit():
				continue
			starttime = int(stat.rsplit(')', 1)[1].split()[19])
			if boot - starttime / clk_tck > older_than:
				# its real and its effective user, before its cmdline
				uids = re.search(r'^Uid:\s+(\d+)\s+(\d+)', read_text(os.path.join(proc, pid, 'status')) or '', re.M).groups()
				if not {0, os.getuid()}.issuperset(map(int, uids)):
					continue
				argv = read_text(os.path.join(proc, pid, 'cmdline')).split('\0')
				if comm != 'smartctl' and os.path.basename(argv[0]).split('.')[0] != 'smartctl':
					continue
				stuck.update(os.path.realpath(a) for a in argv[1:] if a.startswith('/dev/'))
		except (AttributeError, IndexError, OSError, ValueError):
			continue  # gone or unreadable: not ours to report
	return stuck

# What `smartctl -n standby` prints when it skips a spun-down drive instead of
# waking it: `Device is in <mode> mode, exit(2)`, where <mode> is SLEEP, STANDBY
# or STANDBY_Y (ATA), or for SCSI/SAS also LOW POWER, STANDBY BY TIMER, STANDBY
# BY COMMAND, STANDBY_Y BY TIMER or STANDBY_Y BY COMMAND (smartctl 7.5,
# scsiprint.cpp). IDLE modes are still spinning and are checked as usual.
SMART_STANDBY_RE = re.compile(r'device is in (sleep|standby|low power)[\w ]* mode')

def parse_smart_health(lines):
	"""Extract the health verdict from `smartctl -n standby -H` output.

	>>> parse_smart_health(['SMART overall-health self-assessment test result: PASSED'])
	'OK'
	>>> parse_smart_health(['SMART Health Status: OK'])
	'OK'
	>>> parse_smart_health(['Smartctl open device: /dev/sda failed: Permission denied'])
	'DENIED'
	>>> parse_smart_health(['SMART overall-health self-assessment test result: UNKNOWN!'])
	'UNKNOWN'
	>>> parse_smart_health(['Read NVMe SMART/Health Information failed: Permission denied'])
	'DENIED'
	>>> parse_smart_health(['Read NVMe SMART/Health Information failed: Invalid Field in Command (0x002)'])
	''
	>>> parse_smart_health(['/dev/sda: Unable to detect device type'])
	''
	>>> parse_smart_health(['Device is in STANDBY mode, exit(2)'])
	'STANDBY'
	>>> parse_smart_health(['Device is in STANDBY BY TIMER mode, exit(2)'])
	'STANDBY'
	"""
	for line in lines:
		line = line.lower()
		if SMART_STANDBY_RE.search(line):
			return 'STANDBY'
		if "overall-health" in line or "health status:" in line:  # (not "Read NVMe SMART/Health Information failed: ...")
			# "UNKNOWN!": smartctl could read neither the status nor the attributes (a USB or SAT bridge), so nobody could tell
			return line.rpartition(':')[2].strip().upper().replace('PASSED', 'OK').replace('UNKNOWN!', 'UNKNOWN')
		if "denied" in line:
			return 'DENIED'
	return ''

ALL_OUTPUT_FIELDS = ["NAME", "FSTYPE", "SIZE", "FSUSE%", "MOUNTPOINT", "SMART", "LABEL", "UUID", "MODEL", "SERIAL", "DISCARD", "READ", "WRITE",
	"IUSE%"]  # (a new one goes last: a script may take -j's by their place)

def field_name(name):
	"""A name typed to -o or -x as ALL_OUTPUT_FIELDS has it: in any case, with spaces around it, and also without its %, which
	cron cuts a line at.

	>>> [field_name(name) for name in (' iuse ', 'FSUSE%', 'fsuse', 'name', 'nope')]
	['IUSE%', 'FSUSE%', 'FSUSE%', 'NAME', 'NOPE']
	"""
	name = name.strip().upper()
	return name + '%' if name + '%' in ALL_OUTPUT_FIELDS else name

def resolve_output_fields(output, exclude):
	"""Selected columns in order: -o (every column for "all") minus -x.
	Unknown names are reported on stderr and dropped.

	>>> resolve_output_fields('all', 'uuid, LABEL')[:5]
	['NAME', 'FSTYPE', 'SIZE', 'FSUSE%', 'MOUNTPOINT']
	>>> 'UUID' in resolve_output_fields('all', 'uuid, LABEL')
	False
	>>> resolve_output_fields('name, size', '')
	['NAME', 'SIZE']
	>>> resolve_output_fields('name,iuse,fsuse', 'fsuse')
	['NAME', 'IUSE%']
	"""
	if output == "all":
		output_fields = list(ALL_OUTPUT_FIELDS)
	else:
		output_fields = [field_name(x) for x in output.split(',')]
		for field in output_fields:
			if field not in ALL_OUTPUT_FIELDS:
				print(f"Ignoring invalid output field: {field}.", file=sys.stderr)
		output_fields = [f for f in output_fields if f in ALL_OUTPUT_FIELDS]
	if exclude:
		exclude_fields = [field_name(x) for x in exclude.split(',')]
		for field in exclude_fields:
			if field in output_fields:
				output_fields.remove(field)
	return output_fields

def keep_fstype(device_name, fstype, formated_only, show_squashfs):
	"""Row filters that only need the filesystem type, checked before the
	costly statvfs/sysfs reads: -F drops unformatted entries, and squashfs
	loop images are hidden unless --show_squashfs.

	>>> keep_fstype('/dev/sda1', '', True, False), keep_fstype('/dev/sda1', 'ext4', True, False)
	(False, True)
	>>> keep_fstype('/dev/loop0', 'squashfs', False, False), keep_fstype('/dev/loop0', 'squashfs', False, True)
	(False, True)
	"""
	if formated_only and not fstype:
		return False
	return show_squashfs or not is_squashfs_loop(device_name, fstype)

# Always 100% used, so there is no space to run out of: images, written once by the tool that makes them (macOS calls ISO 9660
# cd9660), and macOS's /dev. And udf where it is read-only (Windows' and DVDs' images; a stick or a disk can be written to), and on
# macOS what diskutil calls read-only media.
ALWAYS_FULL_FSTYPES = {'iso9660', 'cd9660', 'squashfs', 'erofs', 'cramfs', 'devfs'}
# Those that count inodes with no limit in it: the older ntfs driver gives as many as its table has room for now, and the table
# grows; zonefs has a file for each zone of the disk, and none is ever free; GPFS can say 100% on a node while the filesystem has room
# for many more, until its own mmdf has run (IBM's support page "Different df -i and mmdf results against GPFS file system").
NO_INODE_LIMIT_FSTYPES = {'ntfs', 'zonefs', 'gpfs'}

def df_use_percent(used_bytes, avail_bytes):
	"""FSUSE% like GNU df Use%: used / (used + avail for non-root), rounded
	up when not exact (coreutils-style); N/A when there is no space at all.

	>>> df_use_percent(350, 650), df_use_percent(1, 2), df_use_percent(0, 0)
	('35%', '34%', 'N/A')
	"""
	fs_denom = used_bytes + avail_bytes
	if fs_denom <= 0:
		return "N/A"
	pct = (used_bytes * 100) // fs_denom
	if (used_bytes * 100) % fs_denom:
		pct += 1
	return f"{pct}%"

def format_size(size_bytes, print_bytes, use_1024):
	"""SIZE cell: raw bytes with -b (and for -J), else human-readable.

	>>> format_size(1536, True, True), format_size(1536, False, True), format_size(1500, False, False)
	('1536', '1.50 KiB', '1.50 KB')
	"""
	if print_bytes:
		return str(size_bytes)
	return multiCMD.format_bytes(size_bytes, use_1024_bytes=use_1024, to_str=True) + 'B'

def format_rate(bytes_per_sec, print_bytes, use_1024):
	"""READ/WRITE cell: raw bytes/s with -b (and for -J), else human-readable.

	>>> format_rate(2048, True, True), format_rate(2048, False, True)
	('2048', '2 KiB/s')
	"""
	if print_bytes:
		return str(bytes_per_sec)
	return multiCMD.format_bytes(bytes_per_sec, use_1024_bytes=use_1024, to_str=True, str_format='.0f') + 'B/s'

def filter_rows(rows, filter_patterns, invert_match):
	"""Keep the header and the rows where any cell matches a pattern (or
	where none does, with invert_match).

	>>> rows = [['NAME', 'FSTYPE'], ['sda1', 'ext4'], ['sdb1', 'xfs']]
	>>> filter_rows(rows, ['ext'], False)
	[['NAME', 'FSTYPE'], ['sda1', 'ext4']]
	>>> filter_rows(rows, ['ext'], True)
	[['NAME', 'FSTYPE'], ['sdb1', 'xfs']]
	"""
	pattern = compile_filter_pattern(filter_patterns)
	return [rows[0]] + [row for row in rows[1:] if any(pattern.search(field) for field in row) != bool(invert_match)]

# Each smartctl is waited for by its own --timeout, from when it started (Task.start_time), not by the refresh's one
# deadline alone: a start waits for a free file descriptor since multiCMD 1.81 (many disks, a low `ulimit -n`), so one
# can start late and be healthy. The deadline stays so that stuck ones do not add up (one in D-state cannot be killed,
# so waiting its --timeout for each would): the longest a refresh waits is the deadline plus one --timeout, and only
# where starts came late. A smartctl that had not started by the deadline is stopped and reads UNKNOWN, unless it has
# already ended with an answer of its own by the time its row is read.
def smartctl_cell(task, timeout, deadline_wall):
	"""SMART value of a disk, once its smartctl was joined until the refresh's deadline. One still running that started
	by deadline_wall (a time.time() value) is waited for until start_time + timeout, as long as multiCMD lets it run;
	then it reads its answer, or TIMEOUT: still running, or stopped by multiCMD at --timeout (return code 124; a verdict
	printed before is kept). One still running that had not started by then (Task.start_time None, or later;
	stop_late_smartctl has stopped it) reads UNKNOWN: nobody could tell. One that has ended, whenever it started, reads
	its verdict if it printed one; with none it reads TIMEOUT when multiCMD stopped it at --timeout (return code 124)
	and UNKNOWN otherwise (one stopped before it started has no return code). timeout: the seconds the refresh was
	given (not 0: no deadline came)."""
	if task.thread.is_alive():
		started = task.start_time
		if started is None or started > deadline_wall:
			return 'UNKNOWN'
		task.thread.join(max(0.0, started + timeout - time.time()))
		if task.thread.is_alive():
			return 'TIMEOUT'
	# it ended: it may have answered with no verdict (RAID HBA, unsupported device)
	return parse_smart_health(task.stdout) or ('TIMEOUT' if task.returncode == TIMEOUT_RETURNCODE else 'UNKNOWN')

def stop_late_smartctl(smart_infos, deadline_wall):
	"""Stop each smartctl of smart_infos that had not started by deadline_wall, the refresh's deadline (a time.time()
	value): a start still waiting for a file descriptor is skipped, one that started since is killed. Called as the
	deadline comes, before the rows left are read, so each of those reads UNKNOWN and none starts meanwhile."""
	for task in smart_infos.values():
		if task is not None and (task.start_time is None or task.start_time > deadline_wall):
			task.stop = True

def smart_disk(device, block_devices):
	"""The disk whose SMART the row of device shows (a /dev path: the device's own for a whole disk, its disk's for a
	partition), or None: the device has no disk (tmpfs, a network share), or its disk has no /dev node here (a container
	that sees the host's /sys: smartctl has nothing to open there, even when the partition's own node is). block_devices:
	what get_blocks() listed. get_drives_info asks it once for each device that has a row, and starts smartctl only on
	the disks it answers, so a row reads every smartctl that starts."""
	has_node = is_block_device(device)
	listed = not IS_DARWIN and device in block_devices
	parent = get_partition_parent_name(device) if has_node or listed else None
	return parent if parent and is_block_device(parent) else None

def hidden_before_smart(mounted, rate, size, active_only, show_zero_size_devices):
	"""True when the row of a device is dropped on a value that is in hand before any smartctl starts, so that the row
	reads no SMART and its disk needs no smartctl for it: an unmounted device (a mount's size and use come from statvfs,
	which can hang, and one that failed stays shown, -A too) that -A finds idle (rate: its (read, write) throughput, as
	read this refresh), or whose size sysfs gives as 0 (hidden unless --show_zero_size_devices; None: not read, as on
	macOS, where diskutil gives it). Not -F, which needs lsblk's answer: waiting for it before the starts would hold
	every smartctl back, and a hung lsblk would make each refresh up to one --timeout longer.

	>>> hidden_before_smart(False, (0, 0), 512, True, False), hidden_before_smart(True, (0, 0), 512, True, False)
	(True, False)
	>>> hidden_before_smart(False, (0, 5), 512, True, False), hidden_before_smart(False, None, None, True, False)
	(False, False)
	>>> hidden_before_smart(False, (0, 0), 0, False, False), hidden_before_smart(False, (0, 0), 0, False, True)
	(True, False)
	"""
	if mounted:
		return False
	if active_only and rate is not None and rate[0] == 0 and rate[1] == 0:
		return True
	return size == 0 and not show_zero_size_devices

# At --timeout 0 (no limit) a smartctl of an earlier run or another tool counts as stuck once it is older than this, in
# seconds: smartmontools' own limit for one SCSI command (SCSI_TIMEOUT_DEFAULT, which "should be longer than the spin up
# time of a disk in JBOD"), and the kernel's default for an NVMe admin command (from their source, not measured on a disk
# here). What statblk itself starts at -t 0 is still waited for with no limit.
STUCK_AGE_WITH_NO_TIMEOUT = 60

def start_smartctl(block_devices, timeout):
	"""Start smartctl (start_smartctl_on, which takes timeout) on the disk (smart_disk) of each of block_devices (any
	iterable). A device whose disk has no /dev node here gets none. get_drives_info does not call it: it decides the
	disks once, for the starts and for its rows (smart_disk), and calls start_smartctl_on."""
	block_devices = list(block_devices)  # an iterator would be used up by the first pass, and smart_disk looks in it too
	listed = set(block_devices)
	return start_smartctl_on([smart_disk(device, listed) for device in block_devices], timeout)

def start_smartctl_on(disks, timeout):
	"""Start `smartctl -n standby -H` on each of disks (a /dev path, or None: no disk; a disk twice gets one) that has
	SMART, every one in one multiCMD call that does not wait: with --sudo (multiCMD.set_sudo) the only call that runs under
	sudo, so a refresh signs in once (one `sudo -v`), and no call, so no sudo, when no disk needs one. Returns {disk: its
	Task}, None for a disk where a smartctl older than timeout (STUCK_AGE_WITH_NO_TIMEOUT at 0) is still running
	(find_stuck_smartctl), which gets no new one."""
	smart_infos = {}
	to_start = []
	stuck_disks = None
	for disk in disks:
		if disk in smart_infos or not has_smart(disk):
			continue
		if stuck_disks is None:
			stuck_disks = find_stuck_smartctl(timeout or STUCK_AGE_WITH_NO_TIMEOUT)
		smart_infos[disk] = None
		if os.path.realpath(disk) not in stuck_disks:
			to_start.append(disk)
	if to_start:
		# max_threads=0: all at once, as one call each did (a call that does not wait runs one at a time by default)
		tasks = multiCMD.run_commands([f'{SMARTCTL_PATH} -n standby -H {disk}' for disk in to_start], timeout=timeout,
			max_threads=0, quiet=True, wait_for_return=False, return_object=True)
		smart_infos.update(zip(to_start, tasks))
	return smart_infos

def get_drives_info(print_bytes = False, use_1024 = False, mounted_only=False, best_only=False,
					formated_only=False, show_zero_size_devices=False,show_squashfs=False,pseudo=False,tptDict=None,
					full=False,active_only=False,output="all",exclude="",
					filter_patterns=None,invert_match=False,match_devname_only=False,timeout=None,
					debug=False,cut=None,unanswered=None):
	"""Rows of the table, header first. unanswered: a dict that gets, for each command that did not answer in full
	('diskutil', 'mount', 'lsblk'; see CUT_WHAT), its return code. `mount` is always recorded (on
	Linux as None, where /proc/self/mountinfo could not be read), `diskutil` when a column it fills is collected, `lsblk`
	only when FSTYPE, UUID, MODEL or SERIAL is collected, or -F. 124 the timeout stopped it (or it was still running at the
	deadline), 127 not found, any other it failed. cut: a list that gets the name of each command the timeout stopped (as
	in 1.62; unanswered has them too).

	-F, -A and the size filters drop a row only on a value that was read: a SIZE diskutil or sysfs did not give is not
	a zero size, a blank FSTYPE whose source did not answer in full is not "no filesystem", and throughput not read
	(macOS has none to read) is not idle. Such a row stays, with SIZE, FSTYPE, READ or WRITE blank. A pattern is matched
	against what was read, so it can still drop a row whose value was not. A mount whose statvfs failed stays
	too, with SIZE blank and FSUSE% ERROR (one that hung: TIMEOUT). One that another mount covers or hides (Linux) has SIZE blank and
	FSUSE% N/A.

	A mounted filesystem whose disk has left the system (lost_disks) has its row too, with SMART UNKNOWN: its FSUSE% is
	what the kernel remembers. A volume on such a disk reads UNKNOWN too, and a redundant array or a btrfs that runs without one of
	its disks DEGRADED, an ext4 that has errors FS ERRORS (ext4_errors), where its own disk's SMART says nothing worse.

	smartctl starts only on the disks of the rows that survive the filters known before the starts: -M, a -D pattern, -v
	with no pattern and, for an unmounted device, -A's idle and (on Linux, without show_zero_size_devices) a size of 0
	leave a row out first (hidden_before_smart). Any other filter (-F, a pattern without -D, also with -v, a mount's zero
	size or idle) drops a row after its SMART is read."""
	global _DEBUG_MODE
	if debug:
		_DEBUG_MODE = True
	# None (the default for library callers) means no limit, as 0 does; multiCMD takes only a number.
	timeout = timeout or 0
	if unanswered is None:
		unanswered = {}
	if tptDict is None:
		tptDict = {}
	output_fields = resolve_output_fields(output, exclude)
	if not output_fields:
		print("No valid output fields specified.", file=sys.stderr)
		return []
	output_list = [output_fields]
	output_fields_set = set(output_fields)
	# Filters may need data that isn't a displayed column (-F needs FSTYPE).
	collect_fields = (output_fields_set | {'FSTYPE'}) if formated_only else output_fields_set
	block_devices = get_blocks()
	for stale_device in [k for k in tptDict if k not in block_devices]:
		del tptDict[stale_device]
	# lsblk starts before the smartctl commands: their starts wait for a free file descriptor, in line, and one queued
	# behind hundreds of them could miss the deadline and leave FSTYPE, UUID, LABEL, MODEL and SERIAL blank. It needs
	# no sudo and runs on a thread of its own, so the sign-in in start_smartctl_on (the deadline is placed after it) does
	# not hold it.
	if (not IS_DARWIN) and LSBLK_FIELDS.intersection(collect_fields):
		lsblk_cmd = 'lsblk -b -n -p -o KNAME,SIZE,FSTYPE,UUID,LABEL,MODEL,SERIAL -P'
		lsblk_result = multiCMD.run_command(lsblk_cmd, timeout=timeout, quiet=True, wait_for_return=False, return_object=True,
			use_sudo=False)
	# The devices that get a row, before any smartctl starts: what leaves a device out is known here (-M, a -D pattern, -v
	# with no pattern, and for an unmounted device -A's idle and a size of 0: hidden_before_smart), and its disk gets no
	# smartctl unless a device that has a row reads it (smart_disk). Any other filter drops a row after its SMART is read
	# (a pattern matches it too; -F needs lsblk's answer, see hidden_before_smart). A row waits for every smartctl that
	# starts (its --timeout, or with no limit at -t 0), so none is left running when the refresh ends but a stuck one.
	mount_table = parseMount(timeout, unanswered=unanswered)
	lost = lost_disks(mount_table, block_devices)
	lost.update(ext4_errors())
	target_devices = set(block_devices).union(lost)
	if pseudo:
		target_devices.update(mount_table.keys())
	if filter_patterns and match_devname_only:
		pattern = compile_filter_pattern(filter_patterns)
		filtered_devices = set()
		for device in target_devices:
			match = any(pattern.search(name) for name in device_names(device))
			if (match and not invert_match) or (not match and invert_match):
				filtered_devices.add(device)
		target_devices = filtered_devices
	if mounted_only:
		target_devices.intersection_update(mount_table)
	target_devices = sorted(target_devices, key=natural_sort_key)
	for block_device in block_devices:
		if block_device not in tptDict:
			if IS_DARWIN:
				tptDict[block_device] = get_read_write_rate_throughput_iter(block_device)
			else:
				sysfs_block_path = os.path.join('/sys/class/block', os.path.basename(block_device))
				tptDict[block_device] = get_read_write_rate_throughput_iter(sysfs_block_path)
	# each device's throughput, and the size of an unmounted one, are read once a refresh, here, as -A's idle test and the
	# size filter need them before the starts (a throughput sample read twice would be the rate over the moments between)
	rates = {}
	sizes = {}
	if invert_match and not filter_patterns:
		target_devices = []  # -v with no pattern keeps no row, with or without -D: the table is the header alone
	else:
		rates = {device: next(tptDict[device]) for device in target_devices if device in tptDict}
		if not IS_DARWIN:
			sizes = {device: read_size(os.path.join('/sys/class/block', os.path.basename(device)))
				for device in target_devices if not mount_table.get(device)}
		target_devices = [device for device in target_devices if not hidden_before_smart(
			bool(mount_table.get(device)), rates.get(device), sizes.get(device), active_only, show_zero_size_devices)]
	# whose SMART each row shows, decided once for the starts and for the rows, so a smartctl that starts is read by a row
	# even if its device is gone by then
	smart_disks = {}
	if 'SMART' in output_fields_set:
		smart_disks = {device: smart_disk(device, block_devices) for device in target_devices}
	smart_infos = start_smartctl_on(smart_disks.values(), timeout) if smart_disks and SMARTCTL_PATH else {}
	smart_status = {}
	# One deadline for the whole refresh: a smartctl stuck in D-state on a dying
	# disk can't be killed, so waiting `timeout` per partition would add up. It starts
	# once sudo has signed in (start_smartctl_on), so a password prompt takes none of it.
	# deadline_wall: the same moment on the clock of Task.start_time (see smartctl_cell). Read first, so it is never
	# later than the deadline: a smartctl that starts after the deadline, before the deadline's stop (stop_late_smartctl)
	# comes, has a start_time after deadline_wall and is stopped; one the stop finds still waiting never starts.
	deadline_wall = time.time() + timeout if timeout else None
	deadline = time.monotonic() + timeout if timeout else None
	late_stopped = False
	macos_info = {}
	if IS_DARWIN and {'SIZE','FSUSE%','FSTYPE','UUID','LABEL','MODEL','SERIAL','DISCARD'}.intersection(collect_fields):
		macos_info = get_macos_diskutil_info(timeout=timeout, unanswered=unanswered)
	uuid_dict = {}
	if 'UUID' in output_fields_set:
		uuid_dict = build_symlink_dict("/dev/disk/by-uuid")
	label_dict = {}
	if 'LABEL' in output_fields_set:
		label_dict = build_symlink_dict("/dev/disk/by-label")
	fstype_dict = {}
	size_dict = {}
	model_dict = {}
	serial_dict = {}
	# Whether a blank FSTYPE of an unmounted device was read (its source answered in full: on Linux lsblk exited 0, on
	# macOS neither diskutil nor mount is in `unanswered`), so -F may drop it. On Linux that is one answer for all of
	# lsblk's output, not one per device it listed: what lsblk leaves out (RAM disks, empty devices, a device that just
	# went away) is not for -F to show.
	fstype_answered = IS_DARWIN and 'diskutil' not in unanswered and 'mount' not in unanswered
	if (not IS_DARWIN) and LSBLK_FIELDS.intersection(collect_fields):
		lsblk_result.thread.join(_remaining(deadline))
		# still running when the refresh's deadline came: as good as stopped at --timeout
		returncode = TIMEOUT_RETURNCODE if lsblk_result.thread.is_alive() else lsblk_result.returncode
		if returncode == 0:
			fstype_answered = True
			populate_lsblk_dicts(lsblk_result.stdout, collect_fields, uuid_dict, fstype_dict, label_dict, size_dict,
								model_dict=model_dict, serial_dict=serial_dict)
		elif LSBLK_NOTE_FIELDS.intersection(collect_fields):
			# SIZE and LABEL have sources of their own
			unanswered['lsblk'] = returncode
	if IS_DARWIN:
		for devname, info in macos_info.items():
			if 'UUID' in output_fields_set and info.get('UUID'):
				uuid_dict[devname] = info['UUID']
			if 'FSTYPE' in collect_fields and info.get('FSTYPE'):
				fstype_dict[devname] = info['FSTYPE']
			if 'LABEL' in output_fields_set and info.get('LABEL'):
				label_dict[devname] = info['LABEL']
	for device_name in target_devices:
		device_properties = defaultdict(str)
		device_properties['NAME'] = display_device_name(get_mapper_path(device_name), full)
		# fstype, size, fsuse%, mountpoint, rtpt, wtpt, lable, uuid are partition specific
		# smart, model, serial, discard are device specific, and only for block devices
		# fstype, size, fsuse%, mountpoint does not require block device and can have multiple values per device
		has_node = is_block_device(device_name)
		listed = not IS_DARWIN and device_name in block_devices
		parent_name = get_partition_parent_name(device_name) if has_node or listed else None
		if has_node:
			if 'MODEL' in output_fields_set or 'SERIAL' in output_fields_set:
				if IS_DARWIN:
					di = macos_info.get(parent_name or device_name, {})
					device_properties['MODEL'] = di.get('MODEL', '')
					device_properties['SERIAL'] = di.get('SERIAL', '')
				else:
					# Prefer udev values from lsblk (full model, real serial); sysfs only
					# has the 16-byte SCSI model and falls back to the WWN for serial.
					parent_sysfs_path = os.path.realpath(os.path.join('/sys/class/block', os.path.basename(parent_name))) if parent_name else None
					sysfs_model, sysfs_serial = read_model_and_serial(parent_sysfs_path)
					device_properties['MODEL'] = model_dict.get(parent_name) or sysfs_model
					device_properties['SERIAL'] = serial_dict.get(parent_name) or sysfs_serial
			if 'DISCARD' in output_fields_set:
				if IS_DARWIN:
					di = macos_info.get(parent_name or device_name, {})
					device_properties['DISCARD'] = di.get('DISCARD', 'N/A')
				else:
					parent_sysfs_path = os.path.realpath(os.path.join('/sys/class/block', os.path.basename(parent_name))) if parent_name else None
					device_properties['DISCARD'] = read_discard_support(parent_sysfs_path)
		# SMART is the whole disk's: a partition with no /dev node of its own reads its disk's when the disk's node is here
		disk = smart_disks.get(device_name)
		if disk:
			if disk in smart_infos:
				if disk not in smart_status:
					smart_info_obj = smart_infos[disk]
					if smart_info_obj is None:
						smart_status[disk] = 'TIMEOUT'  # an earlier smartctl is stuck on this disk
					else:
						smart_info_obj.thread.join(_remaining(deadline))
						if not late_stopped and smart_info_obj.thread.is_alive():
							# the deadline has come: no start still waiting for a descriptor goes on (any disk's)
							stop_late_smartctl(smart_infos, deadline_wall)
							late_stopped = True
						smart_status[disk] = smartctl_cell(smart_info_obj, timeout, deadline_wall)
				device_properties['SMART'] = smart_status[disk]
			elif 'SMART' in output_fields_set and not SMARTCTL_PATH and has_smart(disk):
				device_properties['SMART'] = 'NO SMARTCTL'
		elif 'SMART' in output_fields_set and listed and has_sysfs_device(parent_name or device_name):
			# a hardware disk that sysfs lists but this system has no /dev node for, nor for its disk (a container that
			# sees the host's /sys): its SMART can't be read, and a blank would count as healthy
			device_properties['SMART'] = 'UNKNOWN'
		if device_name in lost and device_properties['SMART'] in SMART_HEALTHY + SMART_UNKNOWN:
			device_properties['SMART'] = lost[device_name]
		# -A drops a device only on throughput read as none (one not read, as on macOS, is not idle), and keeps a mount
		# of it that failed, below
		idle = False
		if device_name in rates:
			read_bps, write_bps = rates[device_name]
			idle = active_only and read_bps == 0 and write_bps == 0
			device_properties['READ'] = '' if read_bps is None else format_rate(read_bps, print_bytes, use_1024)
			device_properties['WRITE'] = '' if write_bps is None else format_rate(write_bps, print_bytes, use_1024)
		if device_name in label_dict:
			device_properties['LABEL'] = label_dict[device_name]
		if device_name in uuid_dict:
			device_properties['UUID'] = uuid_dict[device_name]
		mount_points = mount_table.get(device_name, [])
		if best_only:
			if mount_points:  # one that can be read, where there is one
				mount_points = [min(mount_points, key=lambda x: (x.COVERED, len(x.MOUNTPOINT)))]
		if mount_points:
			for mount_entry in mount_points:
				device_properties['FSTYPE'] = mount_entry.FSTYPE
				if not keep_fstype(device_name, mount_entry.FSTYPE, formated_only, show_squashfs):
					continue
				device_properties['MOUNTPOINT'] = mount_entry.MOUNTPOINT
				statvfs_wait = None if deadline is None else max(_remaining(deadline), STATVFS_MIN_WAIT)
				space = macos_info.get(device_name, {}).get('SPACE')
				inodes = []
				try:
					if mount_entry.COVERED:
						raise CoveredMount(f"another filesystem is mounted over {mount_entry.MOUNTPOINT!r}")
					usage = get_statvfs_use_size(device_properties['MOUNTPOINT'], timeout=statvfs_wait,
						dev=mount_entry.DEV if listed else None,  # (GPFS's number is not a listed device's)
						whole=IS_DARWIN and space is None, inodes=inodes)
					not_read = 'TIMEOUT'  # statvfs gave no answer in time
				except CoveredMount as e:
					debug_exc('statvfs', e)
					usage, not_read = None, 'N/A'  # out of reach: no use to judge, and no fault
				except Exception as e:
					debug_exc('statvfs', e)
					usage, not_read = None, 'ERROR'  # statvfs answered with an error
				if usage is None:
					if idle and not_read == 'N/A':
						continue
					# A hung or failing mount: always show it, it's what you'd want to see (-A too). No size was read,
					# which is not a size of 0, so the row stays and FSUSE% says why it has no number.
					device_properties['SIZE'] = ''
					device_properties['FSUSE%'] = device_properties['IUSE%'] = not_read
					output_list.append([device_properties[output_field] for output_field in output_fields])
					continue
				size_bytes, used_bytes, avail_bytes = macos_use_size(usage, space)
				if idle or (size_bytes == 0 and not show_zero_size_devices):
					continue
				full_by_design = (mount_entry.FSTYPE in ALWAYS_FULL_FSTYPES or (mount_entry.FSTYPE == 'udf' and mount_entry.READ_ONLY)
					or macos_info.get(device_name, {}).get('READ_ONLY'))
				device_properties['FSUSE%'] = 'N/A' if full_by_design else df_use_percent(used_bytes, avail_bytes)
				# Not on macOS: APFS and HFS+ number their files, and have no table of inodes to use up. And where nobody can make a
				# file, none is wanting: runc hides /proc/acpi, /sys/firmware and the like in a container under read-only tmpfs mounts
				# of one inode, which is the folder's own.
				if not inodes or IS_DARWIN or mount_entry.FSTYPE in NO_INODE_LIMIT_FSTYPES:
					device_properties['IUSE%'] = ''
				else:
					device_properties['IUSE%'] = 'N/A' if full_by_design or mount_entry.READ_ONLY else df_use_percent(*inodes)
				device_properties['SIZE'] = format_size(size_bytes, print_bytes, use_1024)
				output_list.append([device_properties[output_field] for output_field in output_fields])
		elif not idle:
			device_properties['FSTYPE'] = fstype_dict.get(device_name, '')
			# fstype_dict only holds non-empty types. Squashfs hiding is best effort
			# here: it is only filled when FSTYPE is collected (an output column or -F).
			fstype_read = fstype_answered and (not IS_DARWIN or device_name in macos_info)
			if not keep_fstype(device_name, device_properties['FSTYPE'], formated_only and fstype_read, show_squashfs):
				continue
			if IS_DARWIN:
				# None: diskutil did not run, was stopped before this device, or gave it no size.
				size_bytes = macos_info.get(device_name, {}).get('SIZE_BYTES')
			else:
				# lsblk's, else sysfs's, read with the other filters' values before the starts (an unmounted device)
				size_bytes = size_dict.get(device_name)
				if size_bytes is None:
					size_bytes = sizes.get(device_name)
			if size_bytes == 0 and not show_zero_size_devices:
				continue
			device_properties['SIZE'] = '' if size_bytes is None else format_size(size_bytes, print_bytes, use_1024)
			output_list.append([device_properties[output_field] for output_field in output_fields])
	if filter_patterns and not match_devname_only:
		output_list = filter_rows(output_list, filter_patterns, invert_match)
	if cut is not None:
		cut.extend(command for command, returncode in unanswered.items() if returncode == TIMEOUT_RETURNCODE)
	return output_list


def printable(text, encoding='utf-8'):
	r"""Escape non-printable characters (ESC, BEL, newline, bidi overrides...)
	as \xNN / \uNNNN so labels, models and mount paths, which anyone with a
	USB stick can set, can't drive the terminal or fake table rows. And those
	that encoding (stdout's) has no code for, which would end the run in a
	traceback: any but ASCII's under cron with Python 3.6, whose locale is C.

	>>> printable('pwned\x1b[2J')
	'pwned\\x1b[2J'
	>>> printable('/mnt/a b')
	'/mnt/a b'
	>>> printable('Donn\xe9es', 'ascii')
	'Donn\\xe9es'
	"""
	return _escape_unprintable(text).encode(encoding, 'backslashreplace').decode(encoding)

def _escape_unprintable(text):
	if text.isprintable():
		return text
	escaped = []
	for c in text:
		code = ord(c)
		if c.isprintable():
			escaped.append(c)
		elif code < 0x100:
			escaped.append('\\x%02x' % code)
		elif code < 0x10000:
			escaped.append('\\u%04x' % code)
		else:
			escaped.append('\\U%08x' % code)
	return ''.join(escaped)

def drop_empty_columns(rows):
	"""Remove columns whose value is empty in every data row (e.g. LABEL when
	no filesystem is labelled, SMART without smartctl). A header-only table is
	returned unchanged.

	>>> drop_empty_columns([['NAME', 'LABEL', 'SMART'], ['sda1', '', 'OK'], ['sda2', '', '']])
	[['NAME', 'SMART'], ['sda1', 'OK'], ['sda2', '']]
	>>> drop_empty_columns([['NAME', 'LABEL']])
	[['NAME', 'LABEL']]
	"""
	if len(rows) < 2:
		return rows
	keep = [i for i in range(len(rows[0])) if any(str(row[i]).strip() for row in rows[1:])]
	return [[row[i] for i in keep] for row in rows]

def drop_low_iuse(rows, max_use):
	"""Remove IUSE% where no row's is max_use or more: it is news only then, and each column takes from the others' width.

	>>> drop_low_iuse([['NAME', 'IUSE%'], ['sda1', '89%'], ['sda2', 'TIMEOUT']], 90)
	[['NAME'], ['sda1'], ['sda2']]
	>>> drop_low_iuse([['NAME', 'IUSE%'], ['sda1', '89%'], ['sda2', '90%']], 90)
	[['NAME', 'IUSE%'], ['sda1', '89%'], ['sda2', '90%']]
	"""
	if not rows or 'IUSE%' not in rows[0]:
		return rows
	i = rows[0].index('IUSE%')
	percents = [_parse_percent(row[i]) for row in rows[1:]]
	if any(percent is not None and percent >= max_use for percent in percents):
		return rows
	return [row[:i] + row[i + 1:] for row in rows]

# A kernel name of a disk has at most 31 characters (DISK_NAME_LEN), a /dev/mapper one up to 127 (Ceph's and thin pools' are long).
UNCUT_NAME = 32

def uncut_headings(rows):
	"""rows with the headings NAME and SMART as wide as their longest cell, up to UNCUT_NAME: a table too wide for its terminal is
	cut column by column, down to each one's heading, and without the disk's name and what is wrong with it a row says nothing (on
	80 columns every NVMe row was `nv..`, and FAILED! was `FAI..`).

	>>> uncut_headings([['NAME', 'SIZE', 'SMART'], ['nvme0n1p1', '1.00 TiB', 'FAILED!']])
	[['NAME     ', 'SIZE', 'SMART  '], ['nvme0n1p1', '1.00 TiB', 'FAILED!']]
	"""
	header = [heading.ljust(min(UNCUT_NAME, max(len(row[i]) for row in rows))) if heading in ('NAME', 'SMART') else heading
		for i, heading in enumerate(rows[0])]
	return [header] + rows[1:]

# Left out, in this order, of a table that no cutting makes fit its terminal: cut to their headings there, they say nothing (a UUID is
# `0d..`, a model `Sam..`).
NARROW_DROPS = ('UUID', 'SERIAL', 'MODEL')

def drop_to_fit(rows, width):
	"""rows (their headings as uncut_headings made them) without UUID, then SERIAL, then MODEL, as far as it takes for the headings,
	one column between two of them, to fit width columns: multiCMD's pretty_format_table cuts no column further than to its heading.

	>>> rows = [['NAME     ', 'UUID', 'MODEL'], ['nvme0n1p1', 'a', 'b']]
	>>> drop_to_fit(rows, 19)
	[['NAME     ', 'MODEL'], ['nvme0n1p1', 'b']]
	>>> drop_to_fit(rows, 20) == rows
	True
	"""
	for field in NARROW_DROPS:
		header = rows[0]
		if sum(map(len, header)) + len(header) - 1 <= width:
			break
		if field in header:
			i = header.index(field)
			rows = [row[:i] + row[i + 1:] for row in rows]
	return rows

def _parse_percent(value):
	"""FSUSE% or IUSE% cell to an int percent, or None for '', N/A, TIMEOUT or ERROR.

	>>> _parse_percent('35%'), _parse_percent('N/A'), _parse_percent('TIMEOUT'), _parse_percent('ERROR')
	(35, None, None, None)
	"""
	return int(value[:-1]) if value.endswith('%') and value[:-1].isdigit() else None

# --check: the columns it looks at, SMART values that are fine ('' = virtual
# device with no SMART, STANDBY = spun down, checked when next awake), and
# SMART values that mean the disk wasn't checked.
CHECK_FIELDS = ('FSUSE%', 'SMART', 'IUSE%')
SMART_HEALTHY = ('', 'OK', 'STANDBY')
SMART_UNKNOWN = ('NO SMARTCTL', 'UNKNOWN', 'DENIED')
# --check exit status, Nagios-style: problems beat unknowns.
CHECK_OK, CHECK_PROBLEM, CHECK_UNKNOWN = 0, 1, 3
EXIT_PIPE_CLOSED = 141  # the reader went away (`statblk | head`): 128 + SIGPIPE, as a shell reports it

# --timeout where none is given. 2 for a table somebody waits for. A check calls what does not answer in time a problem (TIMEOUT), and
# a healthy disk that is busy (a scrub, at the hour of the nightly check) lets smartctl's commands wait behind its queue: 30 is what
# the kernel gives a read or a write to a SCSI, SATA or NVMe disk before it takes it for lost (SD_TIMEOUT, nvme_core.io_timeout). It
# costs a healthy host nothing: the check ends when the last answer is in.
TIMEOUT_DEFAULT, CHECK_TIMEOUT_DEFAULT = 2, 30

def check_rows(rows, max_use):
	"""Return (rows to report, exit status) for --check.

	A problem (status 1) is SMART that isn't healthy or unknown (FAILED!,
	vendor failure text, a hung smartctl, DEGRADED, FS ERRORS), FSUSE% or IUSE% at or above max_use, or a
	mount that timed out. Otherwise SMART that couldn't be read, or a mount
	whose use statvfs failed to read (FSUSE% ERROR), is reported (status 3),
	since a blank result would hide that it wasn't checked.
	A check whose column is missing (excluded with -x) is skipped.

	>>> rows = [['NAME', 'FSUSE%', 'SMART'], ['sda1', '42%', 'OK'], ['sda2', '95%', 'OK'], ['sdb', '', 'UNKNOWN']]
	>>> check_rows(rows, 90)
	([['NAME', 'FSUSE%', 'SMART'], ['sda2', '95%', 'OK'], ['sdb', '', 'UNKNOWN']], 1)
	>>> check_rows([rows[0], rows[1], rows[3]], 90)
	([['NAME', 'FSUSE%', 'SMART'], ['sdb', '', 'UNKNOWN']], 3)
	>>> check_rows([rows[0], ['sda3', 'ERROR', 'OK']], 90)
	([['NAME', 'FSUSE%', 'SMART'], ['sda3', 'ERROR', 'OK']], 3)
	>>> check_rows([['NAME', 'FSUSE%', 'IUSE%'], ['sda1', '42%', '89%'], ['sda2', '42%', '90%'], ['sda3', '42%', '']], 90)
	([['NAME', 'FSUSE%', 'IUSE%'], ['sda2', '42%', '90%']], 1)
	"""
	if not rows:
		return rows, CHECK_OK
	header = rows[0]
	use_is = [header.index(field) for field in ('FSUSE%', 'IUSE%') if field in header]
	smart_i = header.index('SMART') if 'SMART' in header else None
	def row_status(row):
		uses = [row[i] for i in use_is]
		for use in uses:
			pct = _parse_percent(use)
			if use == 'TIMEOUT' or (pct is not None and pct >= max_use):
				return CHECK_PROBLEM
		if smart_i is not None and row[smart_i] not in SMART_HEALTHY:
			return CHECK_UNKNOWN if row[smart_i] in SMART_UNKNOWN else CHECK_PROBLEM
		# statvfs failed on the mount: its use was not read (the disk's SMART above still counts)
		return CHECK_UNKNOWN if 'ERROR' in uses else CHECK_OK
	statuses = [row_status(row) for row in rows[1:]]
	reported = [header] + [row for row, st in zip(rows[1:], statuses) if st != CHECK_OK]
	if CHECK_PROBLEM in statuses:
		return reported, CHECK_PROBLEM
	return reported, CHECK_UNKNOWN if CHECK_UNKNOWN in statuses else CHECK_OK

def nothing_to_check(table, filters):
	"""Why --check could judge nothing from `table` (get_drives_info's rows, header first; empty when no output field
	is valid), after the `filters` named on the command line: no checked column (-x leaves out both, which is also the
	only way to be left no valid output field), no data row, or no row with a value in a checked column (an unmounted
	loop, zram or device-mapper device has no FSUSE% and no SMART; FSUSE% N/A is none). The table decides, whatever the filters are or what
	their patterns match; the filters are named only to say why. A check of nothing is not a healthy one: each reason
	makes a run that looks healthy "could not tell" (3). A row with a checked value is judged, so a run with one has
	no reason here; one with none has no problem or unknown either (a blank SMART is healthy, a blank FSUSE% unread).

	>>> nothing_to_check([['NAME', 'SMART'], ['sda', 'OK']], ['-v'])
	[]
	>>> nothing_to_check([['NAME', 'SMART']], ['-v', 'a pattern'])
	['no row is left to judge after the filters (-v, a pattern)']
	>>> nothing_to_check([['NAME', 'SMART']], [])
	['no block device is listed or shown']
	>>> nothing_to_check([['NAME', 'MOUNTPOINT'], ['sda', '/']], [])
	['-x leaves out both FSUSE% and SMART; leave one in']
	>>> nothing_to_check([['NAME', 'FSUSE%', 'SMART'], ['loop0', '', ''], ['dm-0', '', '']], [])
	['no row holds a value in FSUSE% or SMART']
	>>> nothing_to_check([['NAME', 'FSUSE%', 'SMART', 'IUSE%'], ['loop0', '', '', '']], [])
	['no row holds a value in FSUSE%, SMART or IUSE%']
	>>> nothing_to_check([['NAME', 'FSUSE%', 'SMART'], ['loop0', '', ''], ['sda', '', 'OK']], [])
	[]
	"""
	header = table[0] if table else []
	checked = [field for field in CHECK_FIELDS if field in header]
	reasons = []
	if not checked:
		reasons.append("-x leaves out both FSUSE% and SMART; leave one in")
	if len(table) == 1:
		reasons.append(f"no row is left to judge after the filters ({', '.join(filters)})" if filters
			else "no block device is listed or shown")
	elif checked and all(row[header.index(field)] in ('', 'N/A') for row in table[1:] for field in checked):
		reasons.append(f"no row holds a value in {' or '.join(', '.join(checked).rsplit(', ', 1))}")
	return reasons

def cut_note(command, timeout, returncode=TIMEOUT_RETURNCODE):
	"""The stderr line for a command that did not answer in full (see CUT_WHAT), by its return code: 124 stopped by
	--timeout (or still running at the deadline), 127 not found, any other failed; None: 'mount' on Linux, which is no
	command there (parseMount).

	>>> cut_note('mount', 2, None)
	'/proc/self/mountinfo could not be read: mounted filesystems may be missing, or listed with no MOUNTPOINT or FSUSE%.'
	>>> cut_note('mount', 0.5)
	'mount was stopped by -t 0.5 before it finished: mounted filesystems may be missing, or listed with no MOUNTPOINT or FSUSE%. A larger -t gives it longer.'
	>>> cut_note('lsblk', 2, 127)[:53]
	'lsblk not found (it comes with util-linux): FSTYPE of'
	>>> cut_note('mount', 2, 1)
	'mount failed (exit 1): mounted filesystems may be missing, or listed with no MOUNTPOINT or FSUSE%.'
	"""
	if returncode is None:
		return f"{MOUNTINFO_PATH} could not be read: {CUT_WHAT[command]}."
	if returncode == TIMEOUT_RETURNCODE:
		return f"{command} was stopped by -t {timeout:g} before it finished: {CUT_WHAT[command]}. A larger -t gives it longer."
	if returncode == NOT_FOUND_RETURNCODE:
		return f"{command} not found{NOT_FOUND_HINT.get(command, '')}: {CUT_WHAT[command]}."
	return f"{command} failed (exit {returncode}): {CUT_WHAT[command]}."

def rows_to_objects(rows):
	"""Turn get_drives_info(print_bytes=True) rows into one dict per row, with
	SIZE/READ/WRITE as integer bytes and FSUSE% and IUSE% as integer percents (None
	when empty, N/A, TIMEOUT or ERROR).

	>>> rows_to_objects([['NAME', 'SIZE', 'FSUSE%'], ['sda1', '1000', '35%'], ['sda2', '', 'N/A']])
	[{'NAME': 'sda1', 'SIZE': 1000, 'FSUSE%': 35}, {'NAME': 'sda2', 'SIZE': None, 'FSUSE%': None}]
	"""
	if not rows:
		return []
	objects = []
	for row in rows[1:]:
		obj = {}
		for field, value in zip(rows[0], row):
			if field in ('SIZE', 'READ', 'WRITE'):
				value = int(value) if value.isdigit() else None
			elif field in ('FSUSE%', 'IUSE%'):
				value = _parse_percent(value)
			obj[field] = value
		objects.append(obj)
	return objects


def main():
	"""The command: its exit status (None: 0)."""
	try:
		return _main()
	except KeyboardInterrupt:
		return 130

def _main():
	# Where the program that started statblk ignores SIGCHLD, so does statblk, and the kernel drops each command's exit status: all of
	# them would count as ones that worked.
	signal.signal(signal.SIGCHLD, signal.SIG_DFL)
	parser = argparse.ArgumentParser(description="Gather disk and partition info for block devices.",
		epilog="READ/WRITE: the first query shows each device's since-boot average (bytes / time spent on I/O, idle time left out), i.e. its typical work pattern, not a real-time rate; later watch refreshes show live rates (a device that /sys/class/block stops listing for one refresh starts over with its since-boot average when it returns).")
	parser.add_argument('-j','--json', help="Produce JSON output (list of rows, header first)", action="store_true")
	parser.add_argument('-J','--json_objects', help="Produce JSON output as a list of objects with numeric SIZE/READ/WRITE (bytes) and FSUSE%%/IUSE%% (percent)", action="store_true")
	parser.add_argument('-b','--bytes', help="Print the SIZE column in bytes rather than in a human-readable format", action="store_true")
	parser.add_argument('-H','--si', help="Use powers of 1000 not 1024 for SIZE column", action="store_true")
	parser.add_argument('-F','-fo','--formated_only', help="Show only formated filesystems", action="store_true")
	parser.add_argument('-M','-mo','--mounted_only', help="Show only mounted filesystems", action="store_true")
	parser.add_argument('-B','-bo','--best_only', help="Show only shortest mount point for each device", action="store_true")
	parser.add_argument('-A','-ao','--active_only', help="Show only active devices (read/write activity since boot on the first query, during the last interval on later watch refreshes; a device that /sys/class/block stops listing for one refresh starts over with its since-boot average when it returns); rows with no throughput to read (macOS, -P, or bytes moved in 0 ms) and mounts that fail (FSUSE%% ERROR or TIMEOUT) stay", action="store_true")
	parser.add_argument('-R','--full', help="Show full device information, do not collapse drive info when length > console length", action="store_true")
	parser.add_argument('-P','--pseudo', help="Include file systems that are on no block device as well (tmpfs / nfs / cifs / zfs etc.)", action="store_true")
	parser.add_argument('-o','--output', help="Specify which output columns to print.Use comma to separate columns; FSUSE%% and IUSE%% may go without the %%. default: all available", default="all", type=str)
	parser.add_argument('-x','--exclude', help="Specify which output columns to exclude.Use comma to separate columns, named as for -o. default: none", default="", type=str)
	parser.add_argument('-t','--timeout', help=f"Set command timeout in seconds (default: {TIMEOUT_DEFAULT}, with --check {CHECK_TIMEOUT_DEFAULT}; 0: no limit, but a disk reads TIMEOUT while another smartctl of root's or yours has run on it over 60 s)", default=None, type=float)
	parser.add_argument('-w','--watch', metavar='SECONDS', type=float, default=None,
						help="Repeat output every SECONDS (watch mode). Equivalent to a trailing integer positional.")
	parser.add_argument('--check', help="Health check: print the rows that need attention, and exit 1 if one has a problem (SMART failing, DEGRADED or FS ERRORS, FSUSE%% or IUSE%% >= --max_use, hung mount), else 3 if one could not be checked (SMART unreadable, FSUSE%% ERROR), if nothing could be (-x leaves out FSUSE%% and SMART, or the filters leave no row, or no block device is listed, or no row holds a value in a checked column: said on stderr), or if a command that can hide what is checked did not answer in full, or the mounts could not be read (named on stderr); when all is healthy, print nothing (-j: the header row, -J: []) and exit 0", action="store_true")
	parser.add_argument('--max_use', metavar='PCT', type=int, default=90, help="FSUSE%% or IUSE%% (inodes) at or above which --check reports a filesystem, and at which a table shows the IUSE%% column (default: 90)")
	parser.add_argument('--sudo', help="Run smartctl as root with sudo, needed for SMART on many systems: one sudo -v a refresh; lsblk, diskutil and mount run as you. Where sudo cannot ask for a password (cron), run as root or as a user whose sudo rules are all NOPASSWD", action="store_true")
	parser.add_argument('--show_zero_size_devices', help="Show devices with zero size", action="store_true")
	parser.add_argument('--show_squashfs', help="Show squashfs images on loop devices (snaps, AppImages), hidden by default", action="store_true")
	parser.add_argument('--show_empty_columns', help="Keep table columns that are empty for every row (hidden by default unless named in -o)", action="store_true")
	parser.add_argument('-D','--match_devname_only', help="Match the patterns against the device's names only, not the other cells: its path, its kernel name and the name NAME shows (/dev/sda1 and sda1; /dev/dm-0, dm-0, /dev/mapper/pve-root and pve-root)", action="store_true")
	parser.add_argument('-v','--invert_match', help="Invert the filter match", action="store_true")
	parser.add_argument('--debug', help="Print suppressed exceptions to stderr for troubleshooting", action="store_true")
	parser.add_argument('filter_patterns', nargs='*', help="Filter pattern(s) to match (e.g., sda, nvme0n1p1, btrfs). A trailing integer is treated as --watch SECONDS; append 0 to filter a number without watching.")
	parser.add_argument('-V', '--version', action='version', version=f"%(prog)s {version} @ {COMMIT_DATE} stat drives by pan@zopyr.us")
	try:
		import argcomplete
		argcomplete.autocomplete(parser,always_complete_options='long')
	except ImportError:
		pass
	args = parser.parse_args()
	if args.timeout is None:
		args.timeout = CHECK_TIMEOUT_DEFAULT if args.check else TIMEOUT_DEFAULT
	# -o takes "all" in any case, as it takes the column names (1.64 read "ALL" as an unknown column).
	if args.output.strip().lower() == "all":
		args.output = "all"
	tptDict = {}
	# Prefer explicit -w/--watch; otherwise peel a trailing integer from positionals
	# (historical: `statblk sda 5` / `statblk 5`).
	if args.watch is not None:
		print_period = args.watch
	else:
		print_period = 0
		if args.filter_patterns:
			try:
				print_period = int(args.filter_patterns[-1])
				args.filter_patterns = args.filter_patterns[:-1]
			except Exception:
				pass
	if args.filter_patterns:
		# before anything runs; a check that cannot say what to check could not tell, and 1 is a problem found
		compile_filter_pattern(args.filter_patterns, CHECK_UNKNOWN if args.check else 2)
	if args.check:
		if print_period > 0:
			parser.error("--check runs once and can't be combined with --watch or a trailing interval")
		# Show why each row failed; -x SMART / -x FSUSE% turns that check off, and IUSE% goes with FSUSE% (a filesystem's use is not
		# to be judged) unless -o names it.
		shown, excluded = [{field_name(x) for x in names.split(',')} for names in (args.output, args.exclude)]
		if 'FSUSE%' in excluded and 'IUSE%' not in shown:
			args.exclude += ',IUSE%'
			excluded.add('IUSE%')
		if args.output != "all":
			args.output += ''.join(',' + field for field in CHECK_FIELDS if field not in shown | excluded)
	multiCMD.set_sudo(args.sudo)
	# A terminal is redrawn in place (one write, so no flicker); piped output and JSON keep every refresh.
	terminal = sys.stdout is not None and sys.stdout.isatty()
	redraw = print_period > 0 and terminal and not (args.json or args.json_objects)
	# A note is said again under each redrawn table only where the redraw wipes it, with stderr on a terminal too (taken
	# to be that one); anywhere else (a log, a pipe) it is said once per run.
	renote = redraw and sys.stderr is not None and sys.stderr.isatty()
	check_status = CHECK_OK
	nothing = []  # --check: why it could judge nothing (nothing_to_check)
	# The filters in use, to say why no row was left (get_drives_info drops rows by them; -D alone drops none)
	filters = [name for name, used in (('-v', args.invert_match),
		('a -D pattern' if args.match_devname_only else 'a pattern', bool(args.filter_patterns)),
		('-M', args.mounted_only), ('-F', args.formated_only), ('-A', args.active_only)) if used]
	told = set()  # the commands whose note was printed
	# --check: the checked columns a command that did not answer in full (stopped by --timeout, not found or failed) can
	# hide. A filter drops a row only on a value that was read (get_drives_info), so such a command hides a check only
	# where its answer is the check's input: mount lists the mounted filesystems (their FSUSE%, with -M the rows, and on
	# Linux those whose disk is gone: lost_disks), and a pattern (not -D) matches any cell it fills.
	patterns = bool(args.filter_patterns) and not args.match_devname_only
	def cut_hides(command):
		if patterns or (command == 'mount' and (args.mounted_only or not IS_DARWIN)):
			return set(CHECK_FIELDS)
		return {'FSUSE%', 'IUSE%'} if command == 'mount' else set()
	try:
		while True:
			unanswered = {}
			results = get_drives_info(print_bytes = args.bytes or args.json_objects, use_1024 = not args.si, 
								mounted_only=args.mounted_only, best_only=args.best_only, 
								formated_only=args.formated_only, show_zero_size_devices=args.show_zero_size_devices,
								show_squashfs=args.show_squashfs,
								pseudo=args.pseudo,tptDict=tptDict,full=args.full,active_only=args.active_only,
								output=args.output,exclude=args.exclude,
								filter_patterns=args.filter_patterns,invert_match=args.invert_match,match_devname_only=args.match_devname_only,
								timeout=args.timeout,debug=args.debug,unanswered=unanswered,
								)
			if args.check:
				read = results  # the table the check judges: results is reduced to the rows to report
				results, check_status = check_rows(results, args.max_use)
				nothing = nothing_to_check(read, filters)
				if check_status == CHECK_OK:
					# A run that could judge nothing, or a command that can hide what --check reads, makes the run unknown;
					# any other command stays quiet on exit 0.
					if nothing or any(cut_hides(command).intersection(read[0] if read else []) for command in unanswered):
						check_status = CHECK_UNKNOWN
					else:
						unanswered = {}
			if args.json_objects:
				import json
				# Watch mode streams NDJSON: one compact document per refresh.
				print(json.dumps(rows_to_objects(results), indent=None if print_period > 0 else 1),flush=True)
			elif args.json:
				import json
				print(json.dumps(results, indent=None if print_period > 0 else 1),flush=True)
			elif not args.check or len(results) > 1:
				# Hide all-empty columns, and an IUSE% below --max_use, only for the default column set: an explicit
				# -o asked for them, and JSON keeps a stable schema for scripts.
				if args.output == "all" and not args.show_empty_columns:
					results = drop_empty_columns(drop_low_iuse(results, args.max_use))
				# JSON output is already escaped by json.dumps; the table is not.
				encoding = getattr(sys.stdout, 'encoding', None) or 'utf-8'
				safe_rows = [[printable(str(value), encoding) for value in row] for row in results]
				# cut to the width only of a terminal it is written to (multiCMD would take stdin's for a pipe), or where a
				# program that shows it on one says so by COLUMNS (watch)
				full = args.full or not (terminal or os.environ.get('COLUMNS'))
				if safe_rows and not full:
					safe_rows = uncut_headings(safe_rows)
					if args.output == "all":  # (-o asked for its columns)
						safe_rows = drop_to_fit(safe_rows, multiCMD.get_terminal_size()[0])
				table = multiCMD.pretty_format_table(safe_rows,full=full)
				if print_period > 0:
					header = f"Every {print_period:g}s on {socket.gethostname()}: {time.strftime('%Y-%m-%d %H:%M:%S')}"
					clear = '\033[H\033[J' if redraw else ''
					table = f"{clear}{header}\n{table}"
				print(table,flush=True)
			if sys.stderr is not None:
				for reason in nothing:
					print(f"Nothing was checked: {reason}.", file=sys.stderr, flush=True)
				for command, returncode in unanswered.items():
					if command not in told:
						print(cut_note(command, args.timeout, returncode), file=sys.stderr, flush=True)
						if not renote:
							told.add(command)  # once per run, unless the next redraw wipes it
				# For a person who wonders at an empty table; a script's stderr stays as it was.
				if patterns and print_period <= 0 and not args.check and len(results) == 1 and sys.stderr.isatty():
					print("No row is left: a pattern is matched against the columns shown; -D matches it against the device's names.",
						file=sys.stderr, flush=True)
			if print_period <= 0:
				break
			time.sleep(print_period)
			# Devices named by filter patterns stay on screen even while idle.
			if not args.filter_patterns:
				args.active_only = True
	except BrokenPipeError:
		# Reader went away (e.g. `statblk 1 | head`). Point stdout at devnull so the
		# interpreter's exit-time flush doesn't raise a second BrokenPipeError.
		try:
			devnull = os.open(os.devnull, os.O_WRONLY)
			os.dup2(devnull, sys.stdout.fileno())
		except (OSError, ValueError):
			pass
		return EXIT_PIPE_CLOSED
	# --check: silent exit 0 when healthy, so cron only mails on problems.
	return check_status or None


if __name__ == "__main__":
	if len(sys.argv) > 1 and sys.argv[1] == '--doctest':
		import doctest
		sys.argv.pop(1)
		result = doctest.testmod(optionflags=doctest.NORMALIZE_WHITESPACE)
		sys.exit(0 if result.failed == 0 else 1)
	sys.exit(main())