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
	if tuple(int(x) for x in multiCMD.version.split('.')) < (1, 87):
		raise ImportError('multiCMD too old')
except Exception:
	import sys,types,base64,zlib   # noqa: E401
	multiCMD = types.ModuleType("multiCMD")
	sys.modules["multiCMD"] = multiCMD
	_SRC_B85=r'''
GhUEUqgR;@eKFXroEtI+XA0"N#dR%p25"Bu/ZZLkD+bpCcAc<&;'[Pu9T]`L8lfJN^R<oKSUH+f]l120YV._VP!-:c!?`\4P+BojMa3u=VbWdDFm<3qH
h,.U=F>+[:VXuJfA?FKGr_@C\Xd*PB8`UQ/h\$o?ka%c(\>J;aJ-L+qiEJ+iG:9kL<Fs&/aVZOi-ZAQMoBcRNE=TfE]0C$;*Kp/A[^N`X24?^Ra&1X?o
_FZZQ`R`;3>;_W48@.+5lU&R89P$^R,MhB/tJQb=+V.Ll0aYHncRP71g9D7Dq@,&'Ol#MjB:;0KU?bhf"PlZR]rXLGDLuL+sdr(=;VqH?/lAmHI4=qSa
Q*hnM-59hlM*Cc`_c:grZN>8/cI1nTe@:P1<qc<&t43hfFAa^Bs*[%KXAAT<ne0*?]e:KJY90](Yi/oG/&Yi5.rSeYQ,D2fkrfI:Dr^DII0U/fE@*C&?
9b!$6?q9h?t+(uFiTmA1oSBdGWXCr&UdkLhHnFo`,+-59TY7A>):OdTXp>k`<a:Fi%>sMmeCdT*I?7Z,/kGr0;YZLnTO&,QFGD""pPJVQ..#Mkm5iQuk
hgOg/Vl9_hR`NtOrpf=+LSsC[(T.Lp^Xq?>VV0X<mX9kY(TZd7VF+1W8FGoTe,T+9n;)hidu0tCP<(,l-Mf?b/LhF\MneU+$-kk!C5:R.pMXF*s*SdS^
AUF)a8d&Yo6c])rn1F-kl(>DXP[rLn.u;"^3K;T)LM3>@C0a.nr%lu1urLM%.cTPA4s_Z68GHo0E7-h%HH5r3=bUn)!4aMS$&n*9=$n8(rCg[*?C[:^N
ahh1>P0DFaR0V:[n;HP;DtM`n2"/er+R7.!Y`epZK0crpJImI0eM$hRu$Hhn1rI.:M"Mh-B)0R)WSmR_e02-O2)48U_LMMJP@;4A"EMT,dhR!Ml(mY-K
>CkHcB4!)rC9$i'GhGlQ\)E9-EV]/LI\59l85TPk'*^Is(Nibd\QYM[#S4ktPcP*2K(2cMUspqspsZD/0H[Lf9M<SeL(:t`^TH2sq[5<8Z3c/G,o5Jj<
_r,D3S=;>JtZR%0(b<[i_ljHe?Bc,$'Mgp>:Cg"oSg1`iil,t/TKkF>!^K"gfq*dIS&1,W!!u`1VVX(Q;Zo%"6!QOmb?T"s#JHho!X5:ahe*oq<2g"iT
;7UI[rgI_q/QLMpYo[8U#/tr$.,`>DYE&@,Nlq$K:r=t)oY0[a9s9bUfeenDFS\cG^W?RDRXi.cbNi]'&!m<L!bc_jQq_qjV>:"9jF<cq>K(uQ08"=1n
Y8j8B^On@<K"]c+q&oT#1uH`dL_(&r1)SDaTAr1E%[G$+RH5""jlhU^KO?t3OBYkXbbZ7TJB=>FHlmc`?mfVS=NCQc\GpF/&6QXkj3^"D2tp,pE:Ah,e
<X>_Sboa1:RkJn2_CV!1LDnIC.EYoc^o4W\.7N#cgD&>V2hE+:OnYI"^DLC,X4`h4Ac'D8X+6JL>hY>6(THMc(KG]sF],$g=nrKoZ3S`ZKdUpFpT"`j<
_IAPh6q%M9Lc<cG>@<,*T*IYQU82koE@do^/P70(LM"uh>912Q;bD0*1p3IDmbTE56Ke2mm"!ftM5i",';m"-nm+p%kW!&BiT_neJ,_bb<iO*rn!UL`F
Ol[I%?pMhs'%'db`$t^cSaqoNJm>`+Sg_b(_gk%`h%j?T^X54#e5="+dB$29.X6GFk$u[e*jpTi9B8]u0%rr&(1+1qOn?R;$/?k`LY/MN=^<h5'nmF+K
e%`s`+cLB+l70cq.ek%B:7Hs/XMtBE,EEm18GOBD0rpN&L7jecD"rh[TrM5ar`cHT0CgRMjE-am=]FXp!1;BZc?=M[qSs:@`R0TF-cqo&*N,fj8!3arr
9bWJS_=pVUO[&DjsTtIQ6P)%qsasML7:$5g^KLd9D.l<'`!`t7gC]t7Y;`%YP^GO_!H<D5hgff8YO>\,/kQp5&]CH9OX"(QY@?<7lLXdnEL>tW%c6#QF
nO7gSI;E?AQS-%QG&4@^]Ge]tSq!f]lP8ZVL5IS3*G$JJ1Y<-aYW0*g`'g(sk$lQKHP]Ps!=mYk_Y4O^2Z^?f!j41u3&,cuA[S!H>E9L_u_DJN!p&8Js
&cc;%*7.1NQ6f2)W_7A(R=[s9kLH-#%NJM5CB,9+X2'_hm<o$&H<B83[=iYP1@JXL%n#t*5NUe83765[a)4$/63JXYFW@C6386hf!:2:ZoI%R!t1GFA,
@[fYe4In)>oI`FY#G<gdBN=f!"#^oX"LBUlL\uLND<VcbAr@KQ831MO<\KKJaQJrcSYu$l%3VP7l+414#%JYgN$HuYPP3<g.(-F9e3S!c3MLInLi@Add
pkUr>-F;\.7'BU*P'Vf=+<u?TN<,(H["UitpK<$g137`'%Zh+K%"oF\?/22"O87ATV5qr\XaiV?c;H.SNgJ=ihQr<a[o]<\o!pt]f^>-LeLX]JA8%V*M
TN(d6=C\1A7u;5$)bbqE\O2`B])ZnP"At2"+!p^P4S8%8]J[.bTRCVdbV$mP.GTRb_i2ThN?Y0hKT#GIcLZVV-<<#g"<p3;YOV4"7(=B[t"=3*.Z/Q#Q
XNEiuQJ3/V[(/d]KouhtQQe^T;%j/="1D@kfKPVi,XLZ)M#d2,Z>l7.;qNe4/H<T&7>-eMOM_F#_$s!dqfc`<pQ,#[84k^c(tis#eK&PbkT5`b76RapS
^j`gdZE5`%&ELGI-=ra7Ltm3XD3ZXj0X:`jr*7@k65e0qUQr/2ZT(Qfbf&4_P\q0uQ/)?,X3[s0Z^VcAj&)>EHY"=f>.WX(,4Umd)hM56#".Zb*6HBQq
?O&>V;<MjFke="+%nq*,SoTp5qSHSu6[`0mGo#lm>HpW<C6$e^80.0B$')>PFKDoEsU5(B__Zr!s?!rZUJ1-%SA<Uh+i)"5"QqOGt<"Mmb$FVUPUP)6m
+\9SE$panr3.smMR`9:ei9i\SFVrc]'ZFU`VbHkBE5QN2VP/_gW53,Y8RVt`Y,2JO+t5&P&KH1T%G'Hr5\`D!>WB>S9ro+*[9c.?HFLq5XhbQ\FJ7)-Q
+i3=%9!DA:fQ9pf@ZDU.JgY#B%.?]L@,f)MqRoU#,EN+.PU.BE-Hn+#&o;)r:=,W_@e$-(OoqqV\YN$d@3G9'UgN(MN\WHAoO[O'%?,BDalF",$@;UO^
N4l'$5gFf$t1@F>hC!6.h9(:r1C&:edBo4YT2-382RiBoGe7dZ@]''p9`c'WE(sEbgR#@?jWPG3gE`"Ys`-&@rGh$.f/KD.+\iA3h9[n2f=gremPHj&8
]HCh/H1B34@,`$i7=`jh<>7EX'2'Mi-<!`pY4J0;_*dO?j3_iS/<YVR7mrM;FU1k_(g1qW9gY9*c2O>>%RY8Q]KQRcIKDPfM$>^3<oVs.bN5r(+ah[rU
?DeEf*)&,;H:4\9p!OJrC#MA5\RZC]YO4mWR:Jn/6Rq_E7791M^*L%LI\(*-^4[NR7EnIbjbEcMgZT)`0QbYi5BE5@nAU;qX]2O<2KEOYj#n[?SJEQ_6
KlKp$4K6<:d',MT&WC251`laD%`0S/Tt#]<R:Ll/;?ji0V>"4B,2,'tkun`8nJ&"K7_O8(7gb\IrWHl_,u2;,?ll9'0`h?l.+*N@`eaupD2,NZ'bQs`W
V%$h#pXkA0gH=oXsu=5XQ;dLPAlrka"7R_o1Q8=LEkFT%?PR?$<Hr<hGEk*$%>%U)Y9m`@XtE\mUM\6;+4$Dbk=M>:rNOrM^h-DiKgb0'>#M^<`MeXIM
dh8+/ZDA`#TH7KRC6IRUkHTDIa40*IJ.HRgC]"!TuWhVKt=+.6c;/ECc'M2UBKM-7!@.nbljX0hlU)`KZ]In9l`<Cub_mDYTojKuj=0s'[COBYC4aW?&
`Vq$^uq%+L$>n/b4Neh1`:lf6QtD"tfQiaSb'.7:3i(i+B4Xr6+M>Wh2Ufd&9-r>.++VkgJZM<>eak'_,$]p7HtFVRqOLG1_$:Z\R;-7d-qf\Yu(*"G;
Yn\I?,jo`8bHk5jo#`OAVN3K\s2O'Zn;K.eghZfe/$Q_A,;</E7/Di:Cj5CC`Jgj8*[cAZa<H17Q+.<N3ap6:V0YmNsaU@kmY(!0l,1PW?cY%=<7*l?W
;";*N)5PL$n1krs=*3o9o7MJ"`2h=^n.23M&4-jOIAjGH5-Rda)o>3)GFh+T5k:kHoZWZicGh;kW<0_m;k1ru/I1`8N[T7VlpXR%0M<LWA-k,UD6+aQn
W$/>VGq$IGY4W^]gmH]'!!Flr^<\6G82Zd;R/'?qqu$k1g_-cq_BheP5u`VL6EJp/`8=5_?L)T5NNE)(ceR_cO\VLX%;MUIu7E?UW)/'E'DD1F4Yr])N
6S%&7Q74,e(+"DsS2'Z1UkT2I!m(*3pgM*\,g+"N?d8bj,SS$gLe,XqW2T-+*Sl[SZh:<u'L(fG+*/aAPtV>r97UTkcq6Ngj>X7EXULFcrXcK(@"E#W7
?DKYMj=48`oZ*KWC@cd1k\.T)PE>X@GO%mCYZftsWpH,!QtTg`+j5a@.Q<:2.7m/RoPF2Q34eI@ng_rj([C-5W6QPLZHGJ?Yg&YXs)h2LFV$(B/$R#a#
8&rLNWdNID`25:_l^^<JKbu7&F1f8Wn,dX;#->J9S9$@DTm,\(MSoMJj#f\rMrmgLQjI>DYC$Fop=oU\ZKTo>"D`La[*SaL<pL+IUXmfFDLaXs/Kg*iX
H3&84+F,b*)U^#NT[k"r%.r(2-L%-g82s;ZoILWr&CLNq87i?,Y7%c%,33]@]OOWjZ8pVD2h2"#<6+fiL__o2:8h>1'L3g;;[Z*+7#TQ$TD3Dd.Pc+J6
Lr\MkB5f5HVhb^=[n8oC"'Y9H>X"rTg^]dXq%l=ftqZH`uEOu#$0N0:C[*mTl])ffd@L<RZB9q,mi3(C&WKLA&bKGXj]/81?+Y!UCGm;,3_Y#A1F!7TN
2fNGa0#_i523FeTq*0:"TUE$"%2PdsK)W!(cj32S)VA%,-7Cag@`LUlW<h(>.)u]Z;ZahUI8i%'\+`f%H^WT=3orl.g<B))f)`mb/SU,]"T<G7]Wd*Dn
%NdRP5h2s-Xg8?h@"WmZMa*1kjhlRI%4$<.D)_l>e.MgrR_X&'.S=?]?AA?`kY&0$`[INf?Sb+cPM,-Y@Me3m)bmh`>)g%8!&(QmGNCcZ-qr7_W,K5#T
oa,U6[=6BhjWfsX[PD"Bg#DYgaHh!!-RO&>8pcJqkgrrJ-+dldL?l*XM5VkVErc!gb*FmMk1#$dX[5Xth+OmtP>(ZGbm60Y)OhNu'nabUTqOcUbSsg+U
FY*JMa0/ei]RB*9mI4WA\"DNj_/Dqh%]kcOf`_'U0;[0p$I3:JM6E]j<DY*>A'Tr>[BL'YFHd!.Dulj;R-#<C7.tltI0>ha#;&nE!5*M:WK7HG`fbk]R
Y*RERU27K%91uh)J1RH5_d=GHU/Q]fC2u%G2kKtTP0+,4]9"$gV]%E>tl:Q/q$\)3L^fp7:k<hdlk6X<2p/tmXgSeR,h?<E]*WR>)+fqTp:cdj2h^+g!
?R+?anN;Y>_Ji6j8CQZ;U4#NH47k'_B7d"/r>6G<lbOmC?MJg>SfbdOoG!do#hT/^)2#(WGc`Gjll/4U7A)3Z4%8JI^NH%d'*s!)-RuQ53#uq0J.b6JW
4\"%0ZJnm#F3PDMo0]h)ObZcS1!^ETdc&h/NsaOMAh/Bnd5'A1"*SeXaESVDE?DT=T%8^3cKc0u,gT;],I$K/l^4d_G.hMu\lrRA6Xf<sJ\0>HFUB[U7
1,X[[A?cg-'jW?MH&Tm9@j8g+8IpE%'"#gfX"!e#:#`"UZ5=,i>c)r`Zn`Q%*9?de(<KDS3gY1uu[]4%R?Q5r3o4Wn2B`^VQLccrh1YG_qV76\#=bXT+
R_?<D'n?EIUp'&H:_/H$fl3sGKqGKQos`UBA<as`5BPdsl%dmT2p(@1Bfe"0':ZCkS/#mN\#9F4.JJs-)G4F/]u)eV@R#!m]8;W-EVn&R&(:[!mqdB,F
@Pg_KCFu"nGLSOH:V[J^GBPQ+)]M8.[IIrJrR+,Z_W/HEh]qLSCL/L<SinqNsgq..2U,j""eN4(FPCm)g+t$U@fbM82M`M%_;1P1ACRQ0*4WnZ^O'WW^
\&OS0fd:_m#2!-^/+,8.+pH[IHcf3J@(.[<-ZDd*Acd6/]@Q%`*8$cB\TF0_r92m_f'=6]UC2-0a&N]]'2`ptXtZ)G,QD3M]!Jn@J=Dg=Ief9)$K(lLi
5MkV2/8<Z5mQ9i5RqQmGNZ0N#kgbbqaDAaqdrpO*?S;CK!3#(5=YloNT1W9&t\aLiq$;g4U$X/ALH86P,s.KPanP<&m;*+:%`r9N'5=M`+4076OH_q+=
#%T7m&l\MJ@<OJ9?SI.]a'6\6GrYArI+3Gf2AO=phV9F`M;RC?JV_<'u0b^\VTYY%%?5R9ONCMG7=";eW;^ATt0qco/`LB`X*R^7#S$6J]<AAX\8e.[A
J.sibA.(p7,fKZp8Ec,/ao'#e?1b'0]F5(2;AG*JoZfnD7Hd@q^3kS$0MhqXN-)G&qnV+5<DHPr8J<h\8O<AMoj-jUV>#XEi\Y$ams%?uIOlj4!MA/uG
^%j>:6\oAkLsdL/%sT7_:WHp:&N#SrUSZFKD="<^[*CAJ['1D`s^.1,O]L<m.ekQ.mBpQ'q]af`@'0OUL3!tko6sdprG!1,m(Q2^PIg?X"fg='D;c>pt
A\n`(-H8hXB99GUT6Ri)(I&jKKYJB/`b$_el8V&-5Cf:.@-r(l=<V_`964Gob1+5a#%G"3g6YS3qfSGn_ZDhLtJ4?mQTkfl/G;e03^PrR'c1,R7(ub/9
1Nk38]WRNg8jc^2W5F!d><ahnd+fRBf3H)p4\kuDAHD:pVHjVpt#@bBe3`HkGmN=7GCY!BkFTqN[?i\9Mn6a?(S"a0%NoX*c$(%_<>gAd4*R1IsIo2Rs
ld8DV!]frOX;.Q5V#at?oL\br70=mY<+Y'%qJE2j4lGaKGq^FZl7HW%`B;j.48CN?p`<*FjX>)q23aF#84E!L2MqR/p?3C$CR=\jK.CeZ%n.Hj`mQ15r
FdPQV&fYWZ8mf?T47Z_S,*$>O6Me\&![#S6Z(#lfbsqV]AoLh6\SP^B_/F,2U(CYD#:]3*NDA*f+dKnL'DIabW.545nu+/4N!<p&(2;ueU"jbJ2Wik<=
;,;G]'8qTn(ZE"/nke;=(VTE=<ke:L,i4P&Q^X(hB'%=VHZE(<Mm3P\#d27S*]jM==SE?^LAW$VlVbg=`;Pa<KRaMMq(^*EQd1pXU\gr,d<K/D1fR'']
CSdSp[U*SBf.M+)ToB%uAMKhijse<0@h^CZJ]^[F36?bGBrpJaZE(7oU1*;PH\b7%Zq-6`l3T7Q]=U\uWbZmJ*s/`&]VF0"4:^7YlqCi3kM5+tI.T.bg
n6d@IG>$B[0;";TJ'Y;JA`rBP)<mV"-DXj^3:EAT%+D/WHYe74\h!"f9WY%CLibf6uRVofCRD[f3_b3H+'bugB$]P#1KJ(B<(T,s+/,+H3L(PTgK3jUH
*e(/3.^,VtT9hT["bI'(TBt]+T_LG+?F>%#YjWkSO=G?f@O;'J_&Cs@`:Tj7]W?9G!Q.7ps9@^*=#^7^tD:t/VU(pd5&sQHJrV`d`6D\>R,O3k9lT.L\
R#S.8%DD"@h2o%LUHQg^5%Bf/MEW5bED-#l(?6!*.^;Q='(oHt"B?]8(X@PQ$uOaTndt+%4maO3OXh6Q\@$HkrWRD.Q^CE]m.UJPLfApqD)[C_krQs_k
9sV$UVRif6`i^JJf/D,*ET's7Z5Ls0O4"RWq!!t^/VZhg.3t7MalY+m_.V.NZ(GCX`[T319-ZrJNJuPaUmD:F)mo"##)s'M6SS]AJ6q-@qNjJV,JM:]_
Xgc0eia+FXahT29&WpcElaA?%'b+diDCOnN9Z_&[7Ef)1FOgX61>-Ja0P77C5.T2/<_@Z/JBaROgni6HVVk_nj4<;o\(25/_4!24\Ja/UR.mL=1.3VJ>
Ag,toDc9Su)UY8_fLBj+T'=?N<Y/*n`7Bt"<"L\W.*##6n,XV1Cpphr4;1l3AQ^jP+N<k@nei'Q\J2o`O<hL_sXWk[/BS"5"MGL$_$oY]#c<<faI1\Ou
-;.$:^W=;e8nIMXU(m&c`)CR^60@P3<%:KL\^X>/WS\o50J'i+%N[JI?N2uJc,[+*14!]X?=d?D4P%9X)4MB^fO;F_^OH4Io_l"8sl>&V`J=f&KqPkJd
dBQ'B:9bn7K9D\V@C5ANI_d(#[6/WcDu.OC@1LkM7BNq]o[8?%C)c\Tm\tR^cs#RBg('tLFA08?GhZ7:"kUfQ%D,_XD)V0^12WNP/\m>#;mG]kj=pu2H
n\1F#\M5=KFpDBZCg9.a#eKjgqJEBpS7VV)E0lY&0J/bUD*?6M]N>5DtO2?).-Kd8N!M>7D7j[SjR,i`V96_%t;l?+?f*PX-`QRSMTs4W4m^kV*K2%[9
Zf"i@g((L:#Ob]@UWfJ_b_d+cn@U#De"n=*$3R;`]rVRQSYg%q0.(ao$10b#ipTKkQH.@QN/:6lq>3GZ*u-5G7]oe\MTN+8l#,E8<oNST".*iH#;0KLn
&eaBIM5]c5+F%eTC`:eG(CLI8FpLq)'d\SLOOkHsD[%HZT$A;JTV#S7FUNl_C]`cB_>Lt_!i5Zh\PQL#,-;=b/B)_)..f`h5:,2R?(/!;epJm>R8(>u-
2%bCd5AONO#e=PC..'&O04G,\(<MpI8odG;#5<5//I9`tnb?7$QVum$'+EIj%\ld1,4/^7Slqt#KVuA*ZDaHXu8-l$T%S78Inj/8-Pqm*mqoBP*0,qSj
^]S"gkW(J/^o.``DM_KlX$h7$=!9hlVZI/ra'8md*[lICbtQVP%035jJZD45U_TL51tiOPCVH0q<^X/Pj#R3b>eEXCctGLhp#>$hrVc9@QR>A&AJ>,A4
!GVK"oP-3prp^UXf]h,,L,,Yca%goeehr[,=>m&WO9@<l]0E)5)tkPB;97#3orpDlVSE*rb=H2Icn%#5`sRK2V8A[e,pkGfNTY\FSZ^CQq>,FcpHTS30
t?6bln^\_=4_2]5O\9D]!F=Co*un*6+hD[7%A1(#>T6\\3\T%d?6K0WFAio@kR]*#GO]gdPO1?S8bCUWCqXEYhCi?EU0o'1RQhi^G6ik3K4cr5Q0HESQ
&C_bX<6pcXY^c+F\*WY&,ZjuX+$Fsg9RjB6%'FR%@Of:Kh"dgq"$'1iA99(SlXN;]_)Kq;H5W73N%KZ_E_:/[!VP]T<:&BpH,fchUN)bBk5UE\9-CVbn
C@cmp[-qOTLl7(F"g?grhM^\Tc)H6/$9-@#Q1"/`$g>/IdRW"HOeP7Z/e_gM3Y(>S0$0R12h)dJnH4<WT=U$H8h4Vd9R)fJC@CK(e3L#sK<O86[<'-V/
Ki/^@9;ODPB-"#_3,J5f/\8"')*7/^h#br^/tiP/Ti$VscVO'UG@R)tOL7*$*&h&U3',g3$a^*(8JgL7$i,a?YuEt^QK3MK7N#_5WVZ<fIGjKi^$/NX*
Be8+k)sp1995t41GY2@ROAnL!&*'/c@Z<9hktH_%,d_8*<"$-n][;\TMhdF43DZhT&DH<e!4u3UsJ^!43hMAYKe>e7eN[>g`fdlV,Bf#KoKJZ)c?dE1e
QDLO9dTR\tJa*9HJCmSXh2I`^@Jca<Z2F9U@QG8A9cEPZ_O=E0HkHnr([;luE8'H^jGhXJEPC[e;.ZP(Q2F&Y87".s,+R.fKKs@;G<j^Y)oZmd;r9?[q
h;mKGar3a_9G_\9&K-`6QLcT9t]HLL1'],+6%GEd8gV/_+O;mdjg/mC?!G'j=37QU*k433.<_!m7F/S2pGOoA:Zo9if8/r#!MQFMcYR)^h%/6V=;^?@n
4chUY\)(,5Z\!(nVk6@IKC'/_Q!q8V+:`-0bMfOD+XZT?X?s(k]5eH58:Km,k=@s0iVWN97-ajmsb62ddEL?n_'fC!rD_-+;$dD*W?)ZqE0KN:]k@(4[
aXgR5EY"_62ZYBbAQ>[8W(-H#DX8N'Lf!t%=G-l(S8qIu3>[U#TK_G[1I/>KI),8Y9P3I?M5T-)GNE+WX4Cl>W_i&.Wn&A_S:l,t0Jk:(+.ff=54YJji
9G\HLcZd6d'QHB"`nd$jti2h\\,B[@`_t8F\&kfV]HV4PRZsdSYAH:QBtrPB.,B_dn$Oio##@EBsDMFFn3$&O(4u%LVpX8SK>O-9ojcp?QPa(^HHscHM
mJ)0o`Ad3.,i[aib:1n,W]m!9SP]?r;O,Jp+6@kQ"M#i(]hGGCj)AU37b&r3Z<R[c+e$d#JpK^LgF3Mio`jJ?087J_+-@B]XbbV<)9?2JADOi]7/FG#g
0.MIeOpVo7YYR!p'R`9=@+fJ1I*Y=1@9Y+S3bMS9Bd8pMl&DR#mKdT.D1aDAnu5*h-MH\.[=qLup3p%)<"^\+O9+0%SUq5X[pBd^8]%9/J&^qKs$>A\>
0Kd0:>.uJ5=k`1Qe3?R$M"*?LT(>KL[]PXDa)#7"=F"J?u-m,Ej"1"2N&Yl.T+5QP),"l2-J;s^O4iISG7C9Ft&k3Q`a@D.,:ff=olui0-)iUdEAVJ=J
#=k[(G!^IR[QfE\PcZ"K>r$T',TUMgV@q-^%7E'-CQpH[f,s-K#M,L6p:`ch;+Bn'niD9G1,-"hf=K%7DZM`pXl#fC_ZKf)CZEn:Sjlhd$-+5#=1IlEr
MR]mkCrq]C$eDnaSj41LXV3a-3p^2<>cU0VQ.SX,;mVN1`EL6q]HkQa)"T3e_"U[:72\IP7!IrBj%1OcTUZbeXES9/!NQ[Kj(9ETA1k_,O,+nfP)ZZ_+
$U+>CXbb`U9Q%F4"2SY,rIB`Lu054K7l9*l_r\g$lFLofn`4=P]0Q.[VaRQ',-jJWP2Y^hLCjh&fjeS]BY#.)!/2/CQUKL.TM>7UPF6cP&3$:K&:\-;>
6G0@/sK%YNkgCO)M3(P"iS1#8#$L9jigK;<aCH3m_%=lIgM]p"qr3g./9%74HSm(gh2D`B[Z]+BYO*lQ2[S6IA2a.UR-Y(7XCmeM)Blh?D5,8?[CkpX0
8XsOfHC3Dq+DG#*G:(@MNe"%7D(l=s3L8o@*2b/^ehiICknUl9tR;._<$QQL6-pkYqPGHlgOZfA4kZCR&A!VN0(2p>S3]l0l2rlIV%Yp9ErR`%7bCe[m
]mKE%;PT5:NuW/V*_X[eQATGBpY3-jH-B:_I$F]i1@""D-(oSH9URAB5!qX-@Z9=^s'_EoR]2sI7KfRD?*5kl5&"dA:IEZ5fip6<XuW<d($JIupj['0*
s-:]@NYlOV9e`E/%`D7\Q'3E61;\q#!ZhSBlp`t]T93u&,KId-Mq'X'7b1sUTC91F>,@#B1n.]5-Ge.LMftcZkh<=W^o2gJLJUu$q?+RU6a'MNaB/Q-U
`4hNYm]E9r"M&Dp9W('ViktCP'l7Z"H&eN#bOMj.-j;k2,+MLkW>0L0E/GbluC>dOXi5Ie1pA5:?5=kXTe-Tnp]#iB9:C2=7hlFfM_9p#sQe2b83%)ke
c15`Fb)eD"<=]p@JSPcBT<'Kn!V&QgnaRMUDiY9VJk8])LNp1EmR"IpI%^4((mF/6eng.p1Q&cQLhF1QY*)!@?OTJ=*'*KIAeTT[&%j$lCIfNtV&@ehQ
s*QdUI*p(XHEEUl+Z8n-<]<@H^.&pL0.]0-o0OnXWi5(%gQ4Z//>25F!H>&hEcC:?ZDk$&Oq]tLaCM9h=D%`C8ZYE'+-uW]*gq`i"%QN.JLG@YrH[h[C
?1Ue)U+#9q&rgtZ:B5NBP8=g3kk\>Ohls/.Dq@nPX/a)J-3OQDX:"[;LHG/oF_\./NKiHDKYs@P5&)R[p[/SrpH.@NUb7ru`"l*pD1.LIf9_C(6]bk(>
E@%XE(;]9f(lc(f8-cKBr=U&;:6$l_5I`gl8et1,<8>ARTNlG0Vug=0:H8A)a4UU1k,:QE+D_]VhpmjK`&Gn)*eO-^q0BUcZ_m-%ut+hLJJ]*</pj"D4
>;D.')Be!#J6DceBYpF+i%Be*c'O?[qb!QX>7>:$:-!Dnc2DgV(na>$?jGa#j;on&t12Hel<QIJ<.2r]@m0g54IG=Sp6BpY["XW-B11]/bN-[b3m+>%<
16?1NE^1druMZUM1DkieBjaPJBWRG,=bPIuenBSmOmW/#kRH\$:$QVF"`dW6b#j>Nt'XO*u+GY;e,c20p8"scPpNkpp8@,_qo[CQBE;Y$J>]OFMq5O;S
$Nn0$M2Y_STL$d,!qb^t%kqg-GI6O(C0*9s0KaFV'G!MC$,`12gIQi/Pb.?\`_`Q\Tg$JZPDFHG8=p%Ah69%Pu3o%WsVGTB-`K_L0pL%^:]#@JZUpm2e
(M,L,HX'HO2bTae/jT[U4I`s/'8#4lG)]i48Be*cfH(26Bm#Z$$1)aGO\U)JA()Z(/XpF@Ks<XAE3m-_gl>Ec838c8Yf^Fli4F0/M=%=DoEn5(oX)OU(
oF8GdH!7U+2qq_r'3FRA,X5_iMie_Z)rK9E75-R&Y;4MRcB1o(g?e?,;*!20WuQ^<i9Dtgo8RCj=*eo9Zb7!bN;*krO(tY5_M'g=JP&G-hM1WnS;dR>'
i1#X%qf#h/[=99;9#52Uo-KFjQ,&Ys<=FLXPOenJ"H,8c*sDB.;@OAa!!peS_k2/douTLom,pTj)8/S,9u__&E(uadT>u/9fa)lq1a5XgLgU(9Jq*=;.
*T#DKWhoX)4Hl.ckZMM4'T6_OVM&(':ge:>!'#,Zs7Q6B-,LaLgk?>eDIen@Nigj(l,;&GXI^7)R$G\4HaVh]URV9Pn$j:s88]oE=R29$1LGJ4VU^Chj
>8)+S@oFq]!Pes:KPiH`u&HoEW@ndCq;@?DX>>(VgRFi!>]nP4LRKW`D\fu6-%Q9KIO2K=H]/$'u9AHeLGb>gpR^r[$)m1eU%VE&H(Rr!EqS<_d>_84:
YdkG5;)__jU^@@'D*WVQWp[[r>WPNVeaA+HqCPo?T0.AqqLL3pa%*$ASZ+A*d7_=)oaHle8^F+WCP`bq!;5u^DtQNM)S%DM5ss*IPIC[7o0Is*d1F@;6
YhH8-X]YNj4R]W2Uua]k!GAdk_PekceW^Oe"%G=q',R!Q<661b<.r&ATtJ@Y=KE,ZZM!=IgOkG9W)?TQJB]!`E_]%$4F#Lg02&kWfaHE2/;bF<Bmu'!G
s_%ejL9_$))m8$=tI2V!IO$+Z#Xo$%E7q@[#p$8GYmd@_[et[LV4B3jb"\ePi2"Ue$?MN0:@2O'!i[Z4'FQYRTgK%dpP-\^rS4lgR'h/kmWJ=e[q^2._
/3_&1siJAn>eY'>b#`m"jMl,@a'm&oNTb1Nka.oTM$A#h2P*V'OgbOu\R;43W[XI@/nNEB8M#Jg\B0Yj=XgKTp`=>=W^6X*i+fm8m0/E)/Be76l;m?F:
VGW(##CIs4X)k!B@Hb-kCaVga&U+hR^Yp(LS;2Seb]+38onT!/I.[?_TbG5uoAX/ue`?bEOP3+kiH#`W-Ue9BA0:;OR[=cKG=!EYoALI]^*&<KE4`GeT
U/aqtLloR\>U3fQ2M!./VMc,"&ZutU;PiZ=@WWlq>8i8ge).5[f#Xpl;3s*Gl'L91g(L^"+t"Yfk*b&^WbjS4gN+ZJat]!c`L+0dHJaJt<JSqdq_$`_'
WYWAM="-mUf$NZTiirCo%(Dsj5DPA*F[k\j39mD,B$R)Ys9DaKcem&9'GO@LBPN<(=teqg9.@P\hPDmY6KeG;)&qnB;d/2(!Z,=J2KO06gN`BD)dK[\c
M'+`E'LWFX;Z\8Q(mRC-q/5.u&t0^76d4FM,]#TVIcaFMN$'c)sM`J3JXH2FDWd2TKI0E^\jg'5eo77%X_C%F^=.+5CH%Tek:^Q9hrV0V`p:YNE11dMi
^pb6_LXXG4oSc7uZ"MsIfBjK5g0C;iE-jH)V#3rND5s/to4"1k%H9o6_>U$?Kcm[q-O3rXOq'qh@6ZFZJ?d:.8t,d]Q,*&U=8&0M7*nQrt'*GjiDiGqi
!mI5B#jS+F"-\%<Y\)uo?aSuSGq,Adm?3enN;^$=kf++R!e.1fIW>o&tNS<,@.B!&-V;K&?s7uGF+-KCMCk#Y]9Fm.iU(F,qdSG=<nb++$VVTf0V[%.'
<lalX&"E1K,)]:r@Q#8t3WNJ';\W+D5i=WOGKBZ8?%3\oPoK05:iq,i48^":BKKQ!I(t8GPX<UJM?eS!QfqV4a*g.fLm]7Mlr(<egLZHDXLbUKnOmF1/
)]p<;Je2J#i#_*9Q(%'BHK3F5?_ti]mCEYS`DlHnWb(9Hbo#G9?&O0&?M%@aD&FeE\3@'XI)XDP=?JAFP7.n1Wp<;:.atcXMpF-Y=Ef`_Hqs,0lA9KM,
$[V_f"(+2q'"r'9So@5)60sJlf?ZMOGm6=e6MEhXWOj7=LW/Quu-ppaTi'kLmg^RbZ-D=8DKkXNe\[#MX$JpF8dN2/n/.8Z6efS_[9"dBl3@5e4AMfWp
=@UH#4j5l'[Zl58lLokE/AP&A'Xo"2-o3_WluM"R)M;5/1KFogR@SLr<mB*,GQ8X51QW]1$->N.AUU6m/#Pbb37<E`%Pi[V!#gJ.CM`TCl?"D/X,C996
?;/+Gf.o5_nFo;*Ek1;%$TCGbHlm2CAgYr,$]A+Kp\/*fY'>#e%QU`$?8u*"E!u!-tU2la/ejW#M$D(.U._S-u7:!CDR;\;CW4P])``fOr>`G?1i0HM9
YrE/L'E\bRWM>I)9"H$OP'_p5LEae(&>/JO?5rCX[a_Ga4^63D^aDfoR1I3+X,)aC#.r3Tcqrtqm[MiS[32pk!OJ:Heg"jk5TO.j?D/%,!Ut9Jf7lmU4
s10+K`etm2/pbodj93D"Fl[@A#^7rThKnmG02niEueb(K!q=rajI_dITZd`d;YW^OI]:\o3LWi8T20A%@`S$OgWjLhIhE)XD9W%DO[j?e>3]B8X6roPP
YUNjNV]jZEQ^DPC4mtdG1`;Kp9;hNiSr'44,En6<]fUP@d6.Q(W]]HVb/@IjMF62<P]0<=4Il%SE0fQET/ric5c*/-a5M*\,qR_+`8GnDW3?g)RIP22W
3gGCc=rG$n_JasCe%Kl+f"Qf%FZ47.3$]Q5urMdEtqX)[3#p#EG)*Yd7I<ODGGRu"D;>@#eYK8#(ToFaXB<YStcO^V(PE>@QN1,7m`nSP'oJo3I@<F_Y
qNDn1I)qq2tLo/-2`le:!Ks(=3>2DiG&+Pi%\Lc61Ejk=Cn8ob@nudo#)ltY'>*b_uPDW&.`g*)1'I](ID=T%gcQ%-cA!K?D.%S`WcA3/"G[K49BA(bo
58rbA72Y%=>+H,Z6_Pm0c3F$:>s"K3q\gcXbe!(g+C$h:F3<X1.t5kI*Jcd=4ooV9ZD.'6a0KpLUf?n7LEp'qb=ZAh5+ASh18R<.+.NIljDI"2+>_!m@
4b%8R(..t2pthWSJsc_BI\mb%icAM!)u-6BJcMh0'.5=S\<Vu+`g2D;3:@M$f(\VF_Js/<[mEC%H_^GDd*SGRL>i/-/uqL>OSn&G-P!0;@7VA@>ue!gK
+.nTcI13'tPMT,h;PF\K>!!P+T)8)?C/0(UmPrlP*XoLtaO]5d)YE='U'N=P[fNMIo(K&q@J<A"QB(JG_@!nFXt5H2/q>T7pk6Kk.h=IYudYQPm[)mG&
HId&*L8O\*T"hg8ETTWdO_aABNk7kn8FEsZuLR.eUrhKWkAX#f>!7g/.i,ucBXBVf7cPc"1:3qi?bo_Lu#[iMnnE'A*O2D^bujMX8W'0dKHQ30@O$i#K
aPfINd:@O=eG`aRtQ;h1Xf2B73bY6La\;4a]s&%1Tgmg7,c[5s+T.`Mf(Y'fVX6=4Sbf]>*Kqk)W`&g%,a>h3-)KT@K7%RS,3*UQ:4LUQU?&n-?N=&Zp
ONUti`0'-Gf?SRL6=O#4KN,(uN9<23o+ZH!j(!\#J;Pa7.(G!)@-F)?FR<M]1Rd=.HP6iDO0n,D?t'm7<hm5F]3X0rG#fkjZ\<o&U"r1VEq5[?F3e!#E
F/]TUpGVd,+h3*o9%dlG6bN<=kp&)Bjc)=O-s84WPgf*M1hkJH;\O.V\/]1T]0a3+VFuXP@k-9cGt6m<8%,Akh<_nfn=7sNo%J?L6mP3?jM[.a&r?\lD
PG<8P8-tNkt9e;Rjm5A&k<;;+F%rhna15*tIM@`H4;<kAk]eNkQ=6Zp\\M0!bPf6tI")pbf+>N2FRh6Y3"72FQl*7E4)Ya>Wat$nA]o3ee'#]-H0?Zp1
7gDGBDrc)NV@PmDP;O!RDGfMZo(31p<$;*rkP\cBd?<3o^"&DYgIVS@)=_8E^m9$ule\*/Te2,;H*g%8F$b;/[lCm+h)7rBI\JcIlLfNrXX?,fWV;d+N
hNMeq"E3tkq,cY#&47YhgGa.-mTir6,nH4@!ejuH%"*_.4V&k'`ACap\'*im?>15C9hAt/OlODT;Puj+[RL&u:"H1P5GKP-N[Uo7_6;=3DOUVWaYc$0O
k&/-DPmp9j\QV:^3rDi,NmW:/k'i@])uC%$,^Z#]Y^3*[6S8p^Ha"?48;72LNI1&a(U@"+l$i`+<D^?>faV7\Nq-oFM7FH@]Wd$.Ph#>b-joej9RT$,k
@igQH`O@>&KA*?5m8i:>X''b\7'Mi\!g*uTU8TL!F1UVLcD#&DN,ZCi5CsJF=.8<_;1b1*f"7\frYnp>(G4EdE7eFR1ZD8r@*Y,@Wfhj8$HnYoS%r3<]
@CqP]kE1CU>q@-J5LCV"_@Mm?gjic`4:C^e9NrTUaY;BjN_k.ZgKd:Gsl\gbP<//i(UarV<+J(tsg)mu0liOR2dZ:q1s,34a.`L6S^I),n.Pb^8r-bAj
!VeFb<lL"\s%2M!On/\F"qIQVkEpqsqrO+'2R9s+.dm,K2U/9OpFi5Y(=p=B&tG/1hWTiV,JS*cNVl@,]PgH(!o]H6C`K#).T&lK$&?[)CjmQm,/1L>=
Y\db'*DQ%5-Lg/81XTkWGE8YIVd-L5L_9#KnV\S64AX\^<<6As.'<DaT$=3FRE`^\cLfHC0-EHIo]'m7IWE'V8">%VmiKKG5&`G1[[5s+PZl]hnb\`L(
lBR(X8\LZf(UMpE[RLJA-msR*2:uZQpS(F87:gb-6;nI'81`Frh,Xp,1eE6"MGr&:C*Ehd@2O3aLO3So1maIiOM3L&J?Pba&W56.<o9p<8*YD"`pPg<F
b$*'No#$18+3:7f1`$bn`t[K0uu-Li$'^;VcfX)g&%F@CC.l4'UPaZ,.=#6@ef#i.o"&_/-egNit>II4=)71]h.s**$$&XDR8H/QSiB:_2u3B5?7LPYa
j,I`Ed$X<0!V5pbG;`-J?4kNP5lp7>)(3lW=q2[Ot8uiF6PEYd$JukMY[-amrLg/G%)=DsNccg>RRe*d3L59$5Mo2&cFK8#PYO73(AQm`NF`B\MoKXg\
@[A!,Km9?dNM[5ks>+dX,"6[i#R28+H?W3<>&JC+b7/$;pP;,/F`I+[Ug],sM.[oUd]CZMRJP_`7$gRSGU+Fi^dH*Tgl0"Ai^JE:]Bhn!J9#1etpm^eY
o(Gl%5T96!e+9V9Qk<9DI`STk6E)aKl"(Q<k(ffG9?6e#2b3C@DC9tAl]6f\>Jpr>gG7&cgUs^_1(e1>idOsZ8pt2^Th!_DX#[VkaW+/?^Yj7b\JX<Or
QpfjS<0;E%Hd6#=qYafal0.%P83jO?8q=!?HRIr<QCamS;3^`,1Jtr8OHJeXm.uHHZ$-,]k&[@`W,BDf^1N4eTA&Q6;[j[$-t^rh+n`V[Q;sEP]Oml'A
]N[p@msUq#OD`<5f!&IA6nkbj2GZlWa#SCiZ'`G!8;?g&>GV1E[*RLXO]=;lF*s-q>2>AA;$Zld`fB;`4EMp/&6$o2o'%0\nYOmHem@d.cWEllC/"FeR
7p=/4^BgSQQPWmUf"_h2X7WE=J<p%]0RtFee+$NnMBHB_<=iZK`&X<n+s#V6fo]OHu>.9P\#Kp!4PUWf1:hq6\3Y.$kak7/eVoqa@'Sb43DTh,$2WR2,
-"hg8'JOHgh@Ck'!_Gl->G>6:567ZhlpR!k)kLUZ+H9ER*l<sJTa[q_1p5;bMh!DPC=p1&[d>1QPD*D.M1Sd&(SCbVP(#0Kr'#N)n*/k<t7jgRjD\8$\
^$MP`A.Bi$$C`h:=XLQ;niTAqRFKQu7;L[8]Lk=WOR`"YA[T\PbLH;93J!$lBh_#R=Sa_Q6TI`\SWQ$Mj3G@A9%&F3?i4ijX4=.%d4hn8D-'t_8eQo(Z
jlf9=3bXT)Q;TM3I,$ppJ[46kd2*FcTk5qK&Ss-Jb^:-e[VIu.=8\P^QT;YI_0P.9G4rY0I#0&hrbAhsF$IekDHP,7.isL>%XK>R6YTZWfJfZ^lgBVU-
.N4IgH'q;=@=;L_#5AlDIp1S3&g@9C8+_0cWW*3oamb*X^0Id=J5sV_q'OH>_asY+!rnCYc35NR>gm2'MjhMcg^%aGi0gj/)=t3!=2%N:dL<M,pk]RK^
ms>P>uUjLs:(U;&%2>9/C@,$W8,+&6!-N*VQoiW[fosm'=++d@82D&tLFbBTr!W.0M,j$h'@tF:!YS*n9qHAhoK".RY1A\81hF']pic6U`'F^2mKuOtY
&ohu^J@j)I\t2%FiJcu-#oO.'pqqp6t.q7'A>r_6d4U!]T.OkmgZ&k#bC6L[j]&\++q8tR]:fpEun=dDW3D`nX!nQ&1g9<hd8a,)B%ZADT$it9PI1(ct
TQ0VbDW&gQ9[QdH+PfQd<S46O1f@F7E$%\TW(59<$\s%msMu1Y&4nn:u6h_[\MsHNV9ud9'ochb&YGm*XXRXQ7V9D*r%9?_k#?JsnhgVMTRc./bflVLo
l?[-)6!(ht5$5XOj)4ENoO*P?4]`KEO4<F,^g%jXKi$#<,L_2UhY^OGgX-f=]s9<-rSuKWD[uL2HJrUl*bPNHr%IC;VY`#A%aqh9!%N]D5KChTIdm:"P
MY!Gc**T7E!XM;Za1j#*XC"GZ0:m-.;X]tkO=s:iD45**m_0%0SCMik\09-geJB@dZ\mY/(J.cTCmEGi!fTJn*QY@rK#pjg"k?7rRok1!,Z_9O.6tPcK
@dGqpiIST8+TZJEbI$HM$XupNWB!S&*b3iB,Y\b8I>>XKKi)<!Xnb]6b8Jo'G^E6/[G?h-MaIY[M$lJ2:<lhTi;c45R;Nmrd=\'E!_S-WQLRFl^e',"J
'DXfCJie+_/WL53+pBZI0qKYfqt39-[`DZ6Nj#X8]h#JEU5ruBo$c+gu+rWuL$#jZ@[UoIf#Rr?:;]t=$L<F[/iXXM"MH0T3hi]b=fKl;OIGG(EfNp<'
P.1Wsm-n@a15S9+A8e)EBo*oYcrWcCBic;0Clio*aM<Xnt=@);TI8"GRr3b"nE524f2"?.7jl3Lq+ht1PVgbD_$B0Gc1?;L/i_^9X!!kP28!,r+3c480
B1e2W#Nl90IH=WWbS>kT1eGO"U+!5Wk:"I_e,tmL"LD?NW"1p_[_+PH6570VTno%o.bQ=(-?P*]n=G:A#^dCb-[s96%#4[/M%m&2\)?IWXKE2=+n:28`
blPfMt'?'M/m%G\/bCc<K)aVeB7lS]C%2dof`N>C2c`bJ[L'(G8%_BAblaG(-Nj71TXgs_S@E5`Ak82%H<4O)L$ga"$5URCt3Yu%%^8!NHY5jfKZ-t1Z
,qp1.HeNr*OT.S&cPjT%sl+W[28E,%.2j:D0aG>=G]II)'9aZ"e3P;k40*Um_HcF/.3>niN(nG1fPiHBcS)3hX8b(^grITkKHb+r/"]`KGlmN$&sYYgJ
X8@Pm.0*&e9QH)a).+YB-'2GCNoB6kEXNP0cU6>NJ#kb4H'Csbf?IRF2<+S(*;$>MAX/r:&f?o?I!QfV8ITQ@rP[[Sa=F"amM\EO?U5P/r2nb)^;B2_7
)Q?K,+XZ,SlMDhN;@ms:Z4h!=GE:)dC#;fuZQAu>g[19O'm[*^:YU*,eZ\)VLjph54<J*u[ni%$,"g^)ZJr4_EWmW7sWE*PdTM'J&#\-1'[44Qu.g@)N
($>ta@8^g8oYJDfm>&DZk^e!b4$(B.1iq2ll_7/^6r',BDZ=mmRLV@)nRSnV1YV=R$S6(c"eNqhEDFV7I\:/Q=Y/mLheE%doc)])X?.Xhjn1;d0R:D81
B%St?2=>2X\W$[0A[28$?Vr8r_W,fHG76(/EGkD?VnZiMf_e7LJ(gQ<^]$:MOe0bC=ib84,/J?H@0g:3n5Ju$8`[e*iMtS-D`V1K$F8#!mBh_7GMRs2=
L+`1`Pgt(LLX7;WIL2/n\5JhDCK2DWtO?EU<%F-:4A#J#s:K-Ao;]Zs.kSW2`3N/LiJ.\n8D;r$i:NWCPi(!8t//C=h_l4&Zg!cY\P6.$tRs^^\%;ei8
mEkO+O@WS-RrP%VeNJndh?C"6nAQ<(0.)*[1MB27tZXTL(:d$_&H3_LG+q=Wo`N0^P0U>oI!Z5+`2Kgb:`La?+kls.-=J).CU69fVKHY9JUgiXT%-M#p
!@lK=cN,VN-OQ3VoFHLQF_DMp;.;qS)A\D=AbdFQ0K>k/si.!K(Y.n'kDgf!.3_nSHr;GB2oQ52fIsUt3E"*E6/m1?";l0</@ZDq/$!+7df@<^kTMXZ&
_+*8R@kqr:qoE>](]_puJds'Z-j<MPn.?tmAA&$-`/RSBAH?SsLSkd_jD:9r69:EsS;rO(93q4q'+dW592MRD'1BH4fqE]_ReNq,qiE+9_^!4Q,H?G9/
*6%QX@cqY>4s^DPkU(aR:SD7W`eThUm<qsH\4,M<a#"U`ob@p<S4q#`_\0Hne$cVN42_\8BI2(XOVml\SQSbo`g@B8L#B&JMm.*@:PklC<b&R2\N&HU:
Bk"*D_BhbJ(9R@l&XE0Eo>g=$Te4$1$jF??nH6X,JQS'aJB@1fC<WUskB=[eYej+3>mSkTUhN[.haBdAuo4YMa<4E$9QnFYh*E1@sZ;\CsX.oYG^^>m<
JZQJ#/<9V^-W)=4Np=SPZZ%@slngo==S<+58=<6L/K*b8\mM5%[hE&fG7>'V=V:o&"a3DS);2E;CrkZXI&8HJM4flV9#-F97s.Z>Db?na$ZjSC1_&tWN
,+WE4'j<1"'R13q:Z3-6Ui_@uL95u56ED^En/<A0o&AuGIGK?rWNbZ?'3o1lg]AMj7'j:X&+"DWPK2[\(33Q;N;E-*7/Zo(HD=PS[Z7HV]l<dMb)^l5"
c;[rm125%YJD(=#H*a*CZWBmM9r.A]RF'B/\-<:mBlQMOB1D\#a6tLmYeh$LZN_4YREAIUmqUa*<#a"&XXW=GjK"A>la'c$;B;ChXCWdDQBEbjhWQUcL
=mD-!;:.^=O%\\nkU$)R##`+,L.5GHEtWSf`7&KjSY\5"38Rml^6.aI\=ELR\Rc4b/2aqKrq+J\gOegV4rC4Hr<dVMYG#J!?HcS=Z26V-!PP6d+p<8@&
`u/,NEGsl+\T5*N`,@4D_75$PkTc$&k#jHRY-?S_sXL&9N^dITC\OI1Q>8h3q6Eh5oB&.JIVD*j+6%QB4on%"fbfV4qVE$":rlRJ=tT1Se!u&B'":,tC
*:X"H.Mm17LWjZ*R,6]!XNS9mksJ/DO?c&mi_"hSjW`bYf:XtS52(SSl:eQ.H/$e%-_9C(_;1G,$ilEiSsi`?@VD;@$/LsbI;<TI!&GA5m1YeF^5ND%`
5WQHDgfT!`VYu6hV+N2dJ"dB..TcqLR,/59!dBfiVP[A(k>lg<@dNW%o,10C_XO1.P&iE<F;:U:2er1jN7l1G+P:LiS*8pDi.3mj^$H]I#J^AC],./k!
&em21\om]_Njg4o9nu\P[6XsH+4r<;V)R,/qj-&,jV1;KNYFU@!1rHd]68A8GL1fX"dG'5Q[kFQ3qS+dqq)i9:l$X8I#2JeZDlWa<Bk;`.6Qe?_6)!m:
T[NJn\Qh\GhsGi$?O8*HSh1g'U]D$;3#=3DaJI)((i-tHBnD=i_mc!$]G_H\`+unh.dE#<B%K`_oB&.V@c(k75!66M_P%VF=@3)ESLJ9=rl_:6aq`;3)
m$515SuOK']`0K$ra*D=Ta.&?*d*QP.Bo4-qggI(K/^Hk]f1F,bNZE@>CHX)Y;D\rPK&e9r'95WBV*^PL'K=iOHR72;n6=I=F@/aYtSMueFbQ5u_E'2Y
39gYlj.T;5NbO.JRDIq!u?,Cq65+c8otR"JM`$UoR[3P=@F5#l@$Vmr&Y2j/sr_#1rqJapNYJDcC!J-N?+E+!NG.u;rR7MCg6M(j_bSE$cnCnhn_D,cY
HL2+?VI,b#&#qn5gnUEHW,0+@^OHQY"RnI<_Q3aS^A-N0&3F"oR81!Z\FSj$Y03+hC`D]u1rQlb;]%=2M.)T\mbX'3g[?ALhdOOi6l-QgQ_t]pmZ<`?C
9,4Hdjbg8114Pbbf#HA(lW[XtUmn4@"6DI3LlQUkBQV+?=)lfVi#`jeBQ&FrATm:$%!I?JfckM"H+Tl4?[I3!mn;0m](rH%99f0VO2eLmX$h$JMG$n<Q
QFY7-@p^<F`/il1?F*+k:&.p6)k%T(lT9LdH<OQfFtAIpDE3pfcB/sA0$Ht6&i;N+*"IJ>Lj\brW@lMWLf,ArOb6Pj])>P1pg(Xo6kdd-oZotNaCV%3P
q-Yp4kVORs.Y^.n*L"4Qk@OdFHO*cFi\+Ln9Y:O);mBB!p#cRQpC$7[.&2[Pc'Q>Lhc^"2Jl(Hr`c2LuI!-a-c3=PSO/+WfAP$q+]U2epI9o$Oap.g7P
MSa30A7W;/[cpU6!R3`D-B9;m)%,!H`m"mGjsD_5We9RRs)a\=cGJrc9r[K]5L2]O\R&N9H(FE7.dL_g`Gd\9Q"O:%ql3DJsAV+%D,p$STpM)699P.N4
"8sr7GBh=Fo[7(;l(7JT.><X"8"rSm".I"?e(-qV1e(\9C(r.S2S?c#I<"5t&+CXo)]knV*qjYF_IC_NOZEe)U`d93[T1+a3FlGn!s-UOMM#Js#Ptr2B
Q0_U@[Sgds^Oeeu$)NR3*C=kd%u^F58p"%8Cn93JBkMq1R(^hCDfXqP8pj!f8ro%AAmtp+)_6D0=C.N&=NhKHDJ[Nb+s!kmeTj#AOK;D"Zl-FNNnk0=:
\5MmJ"45@bLpniYuhH*A?L2JXeAp5ZdLRN?0H6qZ(jT-!@''P5.u(s@J,To=\ZH<]Z=Xt=VC("Ukr4+Z4CT]'.Da2W0jCV1pU@dS$;+r#[%TFRpo%2\7
#ltX(e:b]"sQakshKW<Pm#[JO37j6_Yqi6LEpn\T_">mtHr2NFGP]*-nUB[C;g#S]bjUqp;g+H'hEkjD>#nGp5EU!fq;0CuE'jbq]l0:Z%_=597C_PPC
r^O,hFb7=7#d]XC?1ZKl=HCWnA2_dSjjd#8f&dqf)$fn@L&rt4Ea3K,j%;QeNJDH^(lKS&jAD`us#]T_"6m![JFnNs:F!o&Ei>5ugYSDA-\%9_PlF.hn
AL;`;_4'6TcMlr0-A`4Z,G.sc7O>6*22:ioAd4W#@%isZL3E3Bn>5JIerUfLe5Q%F'LSrq>c;u%O*A9urQ(a(b_mgg1bbb']]*&E>)k*,WJ00SNF6kVA
d(ti3SObfHEAVY14WH=k2h`(EauKi+D4V)U-RRdepg$3:==P\eQJ89WL>^b)jGI/Rd\#4X6lg>Y%Ua#)AaPqXMD]t@Q6edH<`_TMQ]UnpJuKI;)D,H@D
)99[13BNSrIE^TNtiHrSB^=K,!Ne1jK&gYgU0Bm6QoRUPAC5s[fJaA78sf\2F+@j3S$]qm3;R"Y?$3ka$0h#=r7?is//pOr@f"1MgkdY:,RF->kXsHIs
<9?T)@RLR!c_GT;i"kj9NV!;-'A#,W[h*[nXSu/UnY.X!64Lo7mZ>:D0^,LHcj1$ikg]\398bC'$;Ne'gOY;"EhhX-<CCDXB4X[?JIC,!rV9.lID5;pb
LInS9SL9$(,"AC5-e2:p+HY4b9u<\(d'I8hSt0#&"W/P"hY>G(6+MVXP%Hl]LH</i2Mf/KZ$JZDFmKfG?+,#FarQO#rKg%BH@85?<L/@@M6TQM(0=-?[
0nb6s_O'_e4Ec*m@c1_:)V;sneAlZ8(U#\)95&2.7>3<`D^7O5Z9M<o(PMc"T5d68CBRm-2E)#7[5VEOW<F-BR&7JqJ$sjd<<@c('+JZQ1$LVBSnp9[i
&W1W]b+&246Pa]KqO$!TJl9),[g/i"hB)&+^H>%o^%hTbeOaf5g&!8M:.`f755+*./JdoEphf@:$iPDmX;D\@%#G^[&_lElU/eLuY&QKH[K^dNk&6`)?
>%_(n(_'^B07ndhC7!tU#g7]aF1"=)uUJ%[FKrk?aM_q,F'8;#ifmUZt%s[SZCNfp2jU)&.tfIkgp:/Y*ub21A%Pl*G0@)=Mn!^\A/P)DWM:/!&oP"OA
QTeV]qEfNjZN_B$^!<`&2YRLC[!_$DL]S^*KgAmK7ChgjXI(kPiE_\]3Vs1GBk9YNLDtCR5M"o[\[<o%B4dhcH8/7WsYhBPCtm_eXGlh9h+f9GeSr>8N
c,il3#@OpZli7TU\tO?W6)W8FI%GEnh/K%5Xd[5YfQG0%/C&gb+_L!grbn67Z@8#W(2Q0#,_N7%b7<e,@njCrVUVfsGY>,'^XQ<[t&@W`aehVI$imH?`
YT(G5?J_c63c]9I^diUU!,2[GLG^a;&m,$`TXlLfmE[f(=ET_Pk#Cb=Y<^(pi<f\Z&CYH%XjIr%P.]Z7!#,o=#?_Ikuje_[V6e_tDkJZF,n_$s.hP+_-
6Y=*IcPQ%=iYO+i^gL)D!A$Cl&o@e^1`]_*5/H7B=*kpNZO6>qP`/go`>tNHB-4GLfn]0?pi#N.P_O%5>hDu"nT+#jo'<M6/fb_Rc_`mPqk*^q]D@'ng
u*f\]LHg+:AGYj7f1&1f_<P\L&JP)F.ni]W#:Uo!tT'Z7X=b\L0#PN\ReWBBQLn>%$h:u<_7T1+C"Q[GYrAhpo)YXEg`(HF\MDk@]!]9U\\A&ne*+5kL
gFC`&>5CNIc3oEP-i40cbF7B3-$`ROi"d$G%E)-6/"8!3/FrX:n8o68m!+4+fE!k#_r(M(/oa##d,/RAj;@(Kqn\PG"(;"(O4G5[.E(!?!@PD(%Fj6`2
:h[YTC;j^#X@+MD]=:jo9^heoV@#4/iu:dW),l7,/u9"NF6q0kQX?,WW;`YK3kXOsA>*%91M%=e3H3imK5P&&'8.b?UGcuK<b\^=?h.'%$Zh]Mc8r:V8
h5CWS-i97Q5=Wp!#H[e6Nqn$M?`uTP]J$"dF5O[Mt5MY)j81C1uI`-&eqH<hCH"?EicBeFuZZ+Mtg*^jPe@3rS003m\"qd5`Q,&@u%4)1)Pj&:%(i!rn
q[PB+EP,f.8,._DJ>E*:TsU?kq-mg3>59S1m=*'](JBHE$R&D3ib5MoCHKoJqIStMC/R\[b/BtVQ+krKkb?#J##g_$8P>$R&>-jH8^6>&bh/CI5Vf=b6
m':'R^k1.G^,`>BC.Z/dt1NXbne!A>bYDEq]nZ3Zt;[&F%VqO\afR@&"U<c1J%/mS5e+!R"s/5'\<E?iC4@$oM$FoB#p-=mo0q:fsUViE%$bclV'buOX
k6P+uNh@-mN5N$mqnf_kT/3>A"hZ^&p412)^qi!D/\=+Yc6YZs^S>/X)E`O4aGk%)DDK6NRo^=X3ZYD?M1_PE?;>D+1m,cg`=oX\DDXnjm-9bN\m-S9a
^I3&0tII-k?ibDp;\U,#g#c@jp6,J"l58c4\>/c?s(cJ_!#\*(*6@W\OoYONN&gR%:5=Kb(:T_6^c0NAM<gpk!3WD/rO_A\h/.J!Zo'l#!@)Z1j-U4uR
;KYS3(,*:HN@gPbT@B>NA3"06fS=8Gmj;>:6PI93mDkdr3mL=%ikW%US2Or>+EJh^!8nQ*&0T%5*RNeFU.AJ#$EnDP'H4W!mcp5]oi2Q0TXof.Z;?9rQ
C3f$7V+OO>!UWd7(5_=M$@RNH5kOO/OUCK'Or;q5/4M#je"9?b1'%J2]1=E<(D6BSNV3V\M&uNJ_9GX%aA:K"re&@N[c#dG%&&h6^JTQc>4qtHb5ptgM
+[@'<]`Sd]d_C%`8C54TK%"`UJM<;JahKJfPGR?q,'Hh<5^`C4[:nj%9D7&Ge47[28*bMOU#^N2a82h).^^,[`HPd7s0Ibb6gleWL-&1bk^sjU*N#P.t
Cs\n<+^@Osgd(PCrhoUR*>0'N.bc,Uc12QJS8Wbjs:1="IU<+bUGhaGVr_j5@`e,P*1":q9'Q;g>PuF`%3((%oqbKXZ9lUf'uspq!(<kpPQ7Y?"`Y-e-
d!:T23;QgR.0aYD@k5^'gf<;RpcobW/LqX-7=#B/'2.X)BrVGoh(Ph*M@kUM8fKQj]'>OGlBhkt^m2"6as2VlieS[9lm_LN(Yr!NOiF:pM)PLWpb8R(O
eU3A:KcSD6rc(E(jJ.a%]TZjCfcnsEgX'<P;NK_O@?9`1'B@e^(Mq^C/1Q8`"6I\G+4!/PShU!%Tf5=0j(@^C0ju%oJ=Hqpa,4A"X1KnjE$WW;M`J3np
1gY3&TlKei`Tr0;G;!:94#!5bF-Gl#m/J-h6L:M,Hln<0qoEatH,,'[]6C`8a,8sm^b+nn%>+tYJ/?nhll(QmlbPETSg'M0FVSCdYNmIi;]C`84VM;uL
i/%3R4u^5fCYI/)<K>MG<Qm<hi$Ouqtq>^!'Pj66t,f@\cJH+l6[d(;HG@^XA14Ok]LM=Uc\dS>sQ\P>)r*U%Z.bHCETmnI'm.\OJtOdTWmnJ^_X2=0V
,h1DG[nTjJuCWfM#UW`#[,'qp@F_'JlG'Pmig<,.\VbZ"DLUNH)r%eJ]jI)geM/UM.XUkJ\?:V2s*Y0BslFBMn^B=#[e-lasWT/OTE:g:M&^lP<"r=Ju
tp*)18<ZTaOG_t;\f^rEfSH2%tG;a.[%6o'21l,&9)]cn!]O$X_L^!`hS;GREYY4($Ie7StJnE*.DqaFHN,@3+bc%bBbmjej10XO4sJthYs@\LQ1G;re
G4%M9Sof[t^LV+cC>r*dO0TnU7JQd1[,HjnCqCIH(T>BCsm=5q'?E?k&FFlV#j.4LN.)A>SG^#<on,:hL_m;9UVCu;H*o%u/!1rMcJ"=i&(Tg]B6dj:I
bpWHtgI5N"`Ea@73Zr5&67c\(jmLq)"$n`NO2ad_jOU&$k&*o<_&%i:.NpOjEAf52[Q]a!MqeqOY"Sq!pjpJ3.p[@O^6P0."/3YJRfdn30#2,(!,:aAn
k!g5ZnAN"3sK:%DZFL<;rST'2p9Vc;Kp4]!fNo5BS;3kJ<4.#jG;JbI-\'B$b78tmkh@(BQH(oMQN35bd31-XF&[=g*BcC"Y-:m=OD&r&6$]Q%8/J'rE
=EOb)=!M2fc.&m*^h_caE(2%->7/BB'JC\A#\c^t;`2["5'>b?Ib80_*go)e&9Mj0Yh6H0/M-Wu=](@\"Y8/=VWRW'HoU(4E,"Cd$.B[V'RmD0mM^NJ?
(#;3G#`kmF>pe?Phoaaf*aHtA1R]F7sjfla_^.R*MpBn4V<YE=>`($DlZ.a>]f?>.Xr%:t)7?eQfs1GRDlKI,@K7(2NPL_4Fj]C"#Qo-^6B!iXLo,9[,
ZA5ep6R=2B*-=7pkfo6:q#\<aG%XZ;:,[SPQi/.&K[K:=tPBcI?7kMoH\n++s>g^7:]=St403c=FT;Y5rqk>0Z47$P,QZ\^'c"@DD%2IL4`DVW0%OmZc
(\j2MLB&R;F!?N\nu8a]V_qK(a2mFhoi^<;m#I>E"Op_TMCUD@<>4Sp9NPcD0uf,h+M+nYAS=4JQ(oR,A"u28<ckn!3N:&?&j%_@/rrM2n&t^6eVD'@(
IuM9@<]8pe`Pc^=umm1[NqKJ`8_N8GObGl8p"<VjHK\GV?.%T!<sNW3.au$l>9S=F;5[4T5<[.Qq>jT_l0]ejZ"LNaRSkcK\DHs#Ei1YU9fQ-7Zs[.4'
SYWTBJb6J`LUPMMAK3FJCEb+F0-g0#b8-d!4K%\'c4chuh`g;;Tn$o1R7e""uIAG9C&$^)qIE6Jt+;-i#.*OG+;BE$cf&1]__.FdBKUg0jlB=i%TDj&,
GKq`!_)gETBjnX=_%)[U+WFlP9#LYRT@mqGHPek[3k(n+D-EMTVOB@r7+jeNS3&o[V$+'l5chA&r8p/)`NE4#>0^X>HI=iEub6$1E1XKYlgS)=$=?!^E
i0KB_Q6TC]"OCO5g=&qM#]pfe<q4*%%+4%>V(YKI46TI.*_7:-`A#HUFkT'UC*!k&O@u3iL0/O&j.uOngPe)(P*%XuC`XITgEgJPoI-UaHs2DJ7rL*;Z
TJ1n\V]OZ8RWi:Wc`*75%hMP")_e</1Y@E>'<9Bm7etJJ'Y<XldD)sd5Q9F;m6==<h8K=8s8DufXfYB9O'\eGA;\i%OUn=dpK7+WU!b$I%sR^N[SC+AP
``aXq)6"KBWq&%RRG;e).bSip_;D:e^_%2oKX6IMl`sS-(WUnVjf%(WXfiO)O/_/Z551Z%QX'R,tJ+P#Q!Y5f84di8mm$T8BH/pTmbaRfp&I0\L"V1%'
/!3jGo&/+AiB"CBfMP$r$a[)MV6C+RAjlZWk3%+N'&D[C"$#Oprs2P79m)F",7D109'p;dC$N>eAFbYN<U;g+'N>(T^!$J?$MbY\pUodPsLnJjbqqh0q
/!20f@VkfObsqW,87@-Xt)K."@Om%tO)+Pj%g^dM@Rd"Kj`jQor@P^L^&OLSR6hPGmk/@E1Y!^esL6+n%/d1s`1\f0JRIJc"'&E+O;K68Wk*DDCHeN>i
Rqp7>f46uRnc0,&]T%ElArr0A%msPmk(lFV]e;Z-9Y$kG:r_p+$QeCu81,=9:i;`ssZ&YJ!fuH&ZH]7$n#T_X?("qG8Y6(&ddd7)"-PYPnC_"'m_$9CT
b:adJkO/V>fQ;HhV1tpmY=e?<O?t`Km78\)"F3E#7]r=4%uFnu#k][m5MrdL(N;CTl+Q=@IH7O.-?2PRG%g5:j5q5U`shlXVlSVa\R*e-+#^>72]?SB+
*CP9RrAa(!][KdOFi/r(8e)Cm),;T,0Y5M%2jMt.bj-;?V_:R\5Z!!E]n\[g?h1krODKk>Yh;:7Co"c]If4_&9#s]9gYHPE&3?oj`8p(NcZ4Xk=sE9#c
umG"P/O+]!R4&QKm[Fn_d*A8EXk,cr6kDo8Q^kZ`+mZCT:UIgKXTKS$2q>bCYh6F1K!#Km",8h@M-6#LTD)R3JR&cp.b9(V(qNOJSY]8Q)1B2J\[6(h=
=/!`o_OTc6rXT`&'lj4U]1&OV9Xjp#jB!iMm."b[OFF.F.!;>4%--.Nsd,(n5],S`[si*+3!d>1/u@%A:H`YpmKi2sijg/.B5>AcT/e>gM<AZMfVf]?\
,()\S7/8'mZpHEnPpN!^`rsE:L0X3i")bn)JUt:4qk\Ws?'i9CqJI.E!&mM9TP!K_Z&b4,-=X;=*Z5`@_QQ2;n+.=4D\dRT((CEr7Ma!;D8.4NV7<RWf
m@,eG]lH,.QF0Xq$0OQ!0F2&^^?JT6m0<7Vj"+>(N8k6A+bb\]_#ocK2G:+TVa/A'3"2E+mR.reU,M@o_m8QR*8lY2QI+dS3i$I<e!U.hSYti=-m+M<W
9Ge#2YhsRfU/5paLhE@&YtI=lr,#IM_Trhi77Bi:h[F*fG8?+4&-C6km/4F$>.9m7_mh,PJPfFB]+;pRicsI^:"$Cknfq"'jEr>[)QTLZ5AWk2HgQro_
^U5)ck/oeQ!<,*R`J3FLbS"=PngA/65\3QQkC"-qOh/_d_^RL691P`]/dkWG(m[#<!9UEJb*S(=lQ?3QkD7@jp61)_,)A6>fRrOd=m7*m8T*NFdr8Zj+
q5K;IC=q781=#ul]ZkRA1RL9k*McOP7?rWh/UgQ_`+X-.bt7?O,Z=TDp@*;H]k%+oq]b`Y,OL]"HA\n6I`DP[h*F&I=R-?t>,$(f0OD"&]tNaVt7cAF]
UU;H.Y^][.$+5t-*Y<ousWl1<M.)<WGq/f"pD5fCu=q"P5OCDO`o7"HTKGVMI_"sr)>i%l;#l03jP*2dd-0c%WVHuC?.^!+KP0,2gP)C.n8I.cl<2Q-M
l)VHn9JY?9.^C`&?0&'7G9(Kl2&B+%N]OS]<>L,CU!burgR?t/`BcCRSY9e5f))MVHGO9#[Xa^J2bBj8MNM5S/&*ZNE]I:l0JC=Rab@eD#gt>pKd(4rf
[rk#$oAPGm3K9mq#a<X\`M3VBgi`"eO;[9jgHICNsOMji\!k8fB#:Ad]-X64dKAY`beB;1lE4G7mHpammjCZ"fM%h?`O$??Nu@>@[Q>-jAY!5%+_,nIc
WqQVBf9A1'$\>q<[GP<`QJ%@;K*C,f(Wk6Yn#h'6<dcW0O"pQ8RPn`I=Y<2[+0*B6GlN`Cg7u,[r&GZ:qf:N<Q_:"#M&oQXg34)D37W*Af-6-OG3:jg3
od'"$30f'2/`rf=fY4?E;%'Ph.N_#F`?q,*X]LEe_dDNRK8e^Vmfc%NcTY?uL1Urq-Tg0G-f\_BGITaFt<BugIbg;\XukS["ig#`UYd$UY#Ya!tAlcQV
41-JX.fc[[8!'NG[.s"p[Nt69`H0.VA*0nhGqo>ns]fnLIU[Q:4;N6d=g\[ukC6Mp9f-;98Q+T.?3e/^R^8b6(Fk`uo][Ck?,I#Q#+HV'PibePjX5j/N
:D3]rJ,?F!s4dSIpV6[qJ,e:'nb9fs\%ht1s8;cOrqkUQp4)nml&1c(_aDY,PM3Sd][+sj<tSQr,JOsPPK*%RT4sLjCbdHl;1msl+0@:e(.OoGi\9oh@
%FgSl'WiT,?moks0,ZBks.S.kPCi@k+4R;)YAE>UBEThc(Zl9%Yfe9TW(4Jp.UVV-":4]50g!6DO9L:[jU]6MKXl3\tN(16O&fN_0Sr&:.5-&_n2m@>d
1_@[>:to$R)A<IG#2%]84[qmquF3$]#!Y8%5ot0/L^!ZiFC=;SocK0gg*A8RKB&I[V+]:p1)'Q9V$E5ZP]g!=J(E_2#EQD(j1o%1X_$VlpS:S=C3aFkY
U7rpeD#gZ)?_M<e0()&34tQ[</nYhhHghaX/Tg1Uojgc*:sqAY!aEG/rHf*KK*._IR6DK!2nHB?LlgGLh^A?O$(7n4s#4rShg/D.`PBF1:7((-1s84m<
7<;UY=:Y<$]4uYP!L*]EmFEHoIk"'fcZYYeNc:J:ZViu]RQmFBZf>ODjqhk5MO6in3W3gED3gISJlD+ATl)0t"4laLrN&/aDFYh<M.L.V!h;7,p:$4"O
8&k=W!d9iZ!nR52-mTP;OG"]3^cHChO]A@^P+Fe8>:'l?N>#(HeZ,\U!L!:Yi5mRY5`&r<a!F'L&ddFcNb3oQ(C7B"V?s2<l_CBJ)4qk$a!H*c@EV(t7
D:uT7ES&"'^>FDc=MB+bpRG+AqbFQe83!R6eW]'b<qI;`b"tkD_9[Ra=(=-LetD,IM4BO;K\0Dc*RF8])%/Fb]q1W]o2@Oj1TZWp"o/AGpU^bPn"'h@9
$_>*u^Lt#\[udfQT,LJ[2hVB8[pZ;BG:S]^tUGEN:n0pVg;dkd9*V#*rVPpLkOA(l%dWHTT#]c*$\XpR6i8G.H5[RXg?(&sj"rmM^Xo(YRe/,Ae?&j4l
r?AcEusWR_"'o>M*4h+GS&V'5Lo_]I6/E4(X\Z6V;,)Da8<i_:k^5!^[Z8B-r(=+m)!!-emDaYT4@4+)?R9@"[Sk3hMknU4PW)bQStK#Wii,E_PcNBqo
3FrKF"oKo9GZ<1jt+>r:^J.=B@l%QN-h![rR&XrFS2nr<QKGQ1j1PuHJEW_\$e];Y"j0$5Q0,S94RRA8c"*eL(a6n2g>2$ciWa&,l*ic+%1ru#kjI:_S
Y,R1fo5<;2T+AP!WTZ3Z5P@dAHo^Aspe:N!T2uCuR!J\dkbuD_RX@l,%Fp_uTDGPpGGLs'TR`0g8WYg^JF-cp0H%$D,bjq8eae)NAW>!AV"5$oE6l#iW
:7=([pjh*1ANC);0u9$,G>pYLW1d2;M[*R\`cs\;bA,6<4^>Onc>)iZH0R]]76eZ]1/d"lVo70]6>e331r>.PfL@mo)7*Tp3nlCNdmof(7(85'lIc;I,
!%NXGogoUI'_RXpinuK-V[t0Q#eR9E%1:2I'U2PgGrq;tj\+mktg;>`D%/`AA]M`k-_%b//=52GBt,_#(G)K`LoT%XKR+VH)OL'UmV/a`Uli^u1_T2hp
.Nq'^pBqIg;K=e@K(R7X=J;cjk#N+,u-q]3;FYY4RR"lq52X*M_,Ea']%Q[uQ)kqdU$<YGi\h@iWoj74$T1;%12Q7>l4Q?>Nb*6>!$T7;iBA3HH3!Jj&
]0FdG&8SqRXNn#e&U<-,QVnMg>Vm5+6EX%1uSZ\<Xl)N`d^lt_T-%9WJlmiUZ<5>:(:0P_6eQ[TBbFbG\\^?+amB)8OPZ,O:$(4ZcL\I;)Ns"M4UB^X1
_=)::4@C'6&3Q##n#n@0oB`Zi5JR3foZb4Ern-]$L]-DpoA9<;n,piEWn-$2\uTPZ9IGI6R'l##pZ$GX^\?b`jBq`Q?K>JgnX#BQo]*,!J*t?a"6oF;D
^,4bIf+'DhtlkepY,:#FN\j''VuCBD@>?[J/^o0kYfMQo`=F72sNBth%5)V^g3B]f<r6f;1$Y<Pn>/\r%jm?NT^0-a)OZB@!IhX=)#Z(7M1DbgOnAeh-
,@*o5(pI5;A62HbL>PpTX>)+*h#TU(qs&VtIIlA,a0&W.Zi!HoCqCL*=R@7a';U]rcFCXO5"."D>$L]A%%8M*7bZg:Ot(ZHQl<a^AEhS!%`'Ch'=X>%L
$IJCXcZjD1]%6PTuQWSZH:$[HtZ?[REAOj?"PGIn?>Q.;6]D3ieNql1DYa5&K9dQE8MUr]N;h978p-sE$d8\M'^R:%K8'!?6?F\<e-F\OW^S(>sg]uJ0
PLOt1KbO9jlIF-J7(a$nuer]!QC$bm'EN@7d[@QV"&=l2t??N/;]1_U]A@,k!d6"W5F7)PFZ2Y_k^5W"4iTI8o5D>`5A,d#9HkZA^nFLM`rs=.gMu>m&
rk4Er@c*b'<&Mi#l))^C$@$07cPN+P4)HqY61cQ,?fO5#"nuu7#'TV;cE=$'mGI@LVdl;gc4`Pa0s!gMBtui;*\NM>#KpW=U%1bS@guCse&$TI3?%5k9
C"9:Dg&I`(C?ZQklNV7PJg6q$7;/:Z$,?J?B;u'&!>5bTE'''
	exec(zlib.decompress(base64.a85decode(_SRC_B85)).decode("utf-8"), multiCMD.__dict__)

version = '1.76'
VERSION = version
__version__ = version
COMMIT_DATE = '2026-12-28'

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
	'diskutil': "an unmounted device may have no SIZE or FSTYPE, and UUID, LABEL, MODEL, SERIAL and DISCARD may be blank or N/A, and a disk image's SMART may read UNKNOWN",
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
			"READ_ONLY": read_only,
			"FSTYPE": fstype,
			"UUID": uuid,
			"LABEL": label,
			"MODEL": model,
			"SERIAL": serial,
			"DISCARD": discard,
			# a mounted .dmg: it has no SMART, as a loop device on Linux has none
			"IMAGE": current.get("Protocol") == "Disk Image",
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

def _statvfs(mountpoint, dev=None):
	"""os.statvfs of the filesystem of device number dev (None: whichever is at mountpoint), on macOS with its counts of blocks whole.
	macOS's statvfs(3) asks statfs(2), which counts in 64 bits, and keeps 32 of them (Apple's Libc, emulated/statvfs.c): a volume over
	16 TiB at 4 KiB a block reads 16 TiB less. statfs is asked itself here, as os.statvfs does from Python 3.13 on (gh-87804), and
	believed where it agrees in what statvfs keeps. Else statvfs's answer stands (a Python without ctypes)."""
	st = os.statvfs(mountpoint)
	# stat tells two things that statvfs does not: an XFS that shut itself down (statvfs answers from memory as before, stat fails with
	# EIO: measured on kernels 3.10 and 6.1), and that this filesystem was unmounted since the mounts were read
	if dev is not None and os.stat(mountpoint).st_dev != dev:
		raise FileNotFoundError(f"another filesystem is at {mountpoint!r}")
	if not IS_DARWIN:
		return st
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

def _statvfs_with_timeout(mountpoint, timeout, dev=None):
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
			result['st'] = _statvfs(mountpoint, dev)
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

def get_statvfs_use_size(mountpoint, timeout=None, dev=None, inodes=None):
	"""Return (total_bytes, used_bytes, avail_bytes) like GNU df, or None if
	statvfs did not answer within `timeout` seconds (None = wait forever).
	An error statvfs answers with (EIO, a dead FUSE mount, a directory this user cannot search) is raised: it is
	no size of 0. dev: the filesystem's device number, where it is known: FileNotFoundError where another one is at mountpoint, and an
	XFS that shut itself down raises EIO only with it (_statvfs).

	used = (f_blocks - f_bfree) * frsize  — actual allocated blocks, not counting
	root-reserved space as used. avail = f_bavail * frsize (space non-root can use).
	FSUSE% should be used / (used + avail), matching df Use%.
	inodes: a list that gets the inodes used and those free, where the filesystem counts them: not btrfs, FAT or exFAT (0 of 0),
	nor one that says more are free than there are (WSL's /mnt/c), nor Ceph, whose 2^64-1 free ones are -1 here: Python reads each count
	as a signed number.
	"""
	if timeout is None:
		st = _statvfs(mountpoint, dev)
	else:
		st = _statvfs_with_timeout(mountpoint, timeout, dev)
		if st is None:
			return None
	block_size = st.f_frsize if st.f_frsize > 0 else st.f_bsize
	total = st.f_blocks * block_size
	avail = st.f_bavail * block_size
	used = (st.f_blocks - st.f_bfree) * block_size
	if inodes is not None and st.f_files > 0 and 0 <= st.f_ffree <= st.f_files:
		inodes.extend((st.f_files - st.f_ffree, st.f_ffree))
	return total, used, avail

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
	over / is never reached, and covers nothing: a path starts at the root, and looks at no mount there. A kernel can have two at one place
	(one that propagates under another; seen on 3.10 and 6.1): a path reaches the first.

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
	it was not there at the start, mdadm's udev rule took it out as it left), until a new one is rebuilt; a btrfs of
	mount_table that is mounted without one of its devices; and an LVM volume that was activated without one of its disks, as LVM does
	by itself with a RAID: a device with nothing under it stands in the disk's place, `<volume>_rimage_1-missing_0_0`, or, once the
	disk was taken out of the group (vgreduce --removemissing), `<volume>_rimage_1` itself, and `_rmeta_1` beside each. One that nothing
	lies on (`holders`) is no part of a volume: LVM can leave it there once the disk is back (from its source: it looks for the one to
	remove by the group's and the volume's plain names, where the device's name has each hyphen of them twice).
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
			if (not states and re.search(r'(_r(image|meta)_\d+|-missing_\d+_\d+)$', read_text(os.path.join(sysfs, 'dm', 'name')) or '')
					and os.listdir(os.path.join(sysfs, 'holders'))):
				return 'DEGRADED'  # LVM's, for a disk that was not there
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
	found an error since its last e2fsck. The count is kept on the disk, so it outlives a reboot and a new mount (but where the disk
	took no write any more), and a whole e2fsck sets it to 0. Nothing else says it on every kernel: after an error an ext4 goes on, or takes no more writes (errors=remount-ro, a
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
	SMART, every one in one multiCMD call that does not wait, all at once, on macOS one after the other: with --sudo
	(multiCMD.set_sudo) the only call that runs under sudo, so a refresh signs in once (one `sudo -v`), and no call, so no
	sudo, when no disk needs one. Returns {disk: its Task}, None for a disk where a smartctl older than timeout
	(STUCK_AGE_WITH_NO_TIMEOUT at 0) is still running (find_stuck_smartctl), which gets no new one."""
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
		# max_threads=0: all at once. On macOS one after the other: disk0 and the APFS containers on it are one SSD, which takes one
		# smartctl at a time; a second one says "IOCreatePlugInInterfaceForService failed" (measured on macOS 26 with smartctl 7.5)
		tasks = multiCMD.run_commands([f'{SMARTCTL_PATH} -n standby -H {disk}' for disk in to_start], timeout=timeout,
			max_threads=1 if IS_DARWIN else 0, quiet=True, wait_for_return=False, return_object=True)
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
	its disks DEGRADED, else an ext4 that has errors FS ERRORS (ext4_errors), where its own disk's SMART says nothing worse.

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
	# DEGRADED stays: an ext4's error can be years old, and must not hide that the array under it has lost a disk since
	lost.update((device, errors) for device, errors in ext4_errors().items() if lost.get(device) != 'DEGRADED')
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
	# even if its device is gone by then. Before macOS's diskutil, which takes a second or more: a disk that leaves meanwhile
	# must read UNKNOWN, not blank.
	smart_disks = {}
	if 'SMART' in output_fields_set:
		smart_disks = {device: smart_disk(device, block_devices) for device in target_devices}
	# diskutil answers before the first smartctl starts: as it begins it holds the disks for a moment, and a smartctl that comes then cannot
	# open its disk (12 of 150 runs with an SSD that is well read UNKNOWN, none in this order; macOS 26, 2026-12-28)
	macos_info = {}
	if IS_DARWIN and {'SIZE','FSUSE%','FSTYPE','UUID','LABEL','MODEL','SERIAL','DISCARD','SMART'}.intersection(collect_fields):
		macos_info = get_macos_diskutil_info(timeout=timeout, unanswered=unanswered)
	# a mounted disk image (.dmg) has none to read
	smart_disks = {device: disk for device, disk in smart_disks.items() if not macos_info.get(disk, {}).get('IMAGE')}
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
				inodes = []
				usage, not_read = None, 'N/A'  # covered: out of reach, no use to judge, and no fault
				dev = mount_entry.DEV if listed else None  # (GPFS's number is not a listed device's)
				if not mount_entry.COVERED:
					try:
						usage = get_statvfs_use_size(mount_entry.MOUNTPOINT, timeout=statvfs_wait, dev=dev, inodes=inodes)
						not_read = 'TIMEOUT'  # statvfs gave no answer in time
					except Exception as e:
						debug_exc('statvfs', e)
						# statvfs or stat answered with an error; a disk's filesystem that is not there was unmounted since the mounts were read
						if dev is None or not isinstance(e, FileNotFoundError):
							not_read = 'ERROR'
				if usage is None:
					if idle and not_read == 'N/A':
						continue
					# A hung or failing mount: always show it, it's what you'd want to see (-A too). No size was read,
					# which is not a size of 0, so the row stays and FSUSE% says why it has no number.
					device_properties['SIZE'] = ''
					device_properties['FSUSE%'] = device_properties['IUSE%'] = not_read
					output_list.append([device_properties[output_field] for output_field in output_fields])
					continue
				size_bytes, used_bytes, avail_bytes = usage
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