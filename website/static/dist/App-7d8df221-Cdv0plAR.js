import{c as Pn,t as Gn}from"./rolldown-runtime-RhRcrUX0.js";import{a as Oi,c as qi,d as Wn,i as Di,l as Hi,n as pn,o as Re,p as $n,r as _n,s as Sn,t as Ni}from"./index-ba872692-syTatVos.js";import"./esm-Cyx5VMGB.js";import{t as Zi}from"./es5-B50k5QWp.js";var ji=Gn(((J,ct)=>{var bt;(function(vt,Lt){typeof J=="object"&&typeof ct=="object"?ct.exports=Lt():typeof bt=="function"&&bt.amd?bt([],Lt):typeof J=="object"?J.QRCodeStyling=Lt():vt.QRCodeStyling=Lt()})(self,(function(){return(()=>{var vt={192:(Tt,Et)=>{var ie,Me,ue=(function(){var he=function(et,tt){var Y=et,$=ye[tt],D=null,st=0,ot=null,rt=[],Z={},zt=function(S,E){D=(function(k){for(var V=new Array(k),N=0;N<k;N+=1){V[N]=new Array(k);for(var q=0;q<k;q+=1)V[N][q]=null}return V})(st=4*Y+17),H(0,0),H(st-7,0),H(0,st-7),x(),p(),A(S,E),Y>=7&&C(S),ot??=P(Y,$,rt),I(ot,E)},H=function(S,E){for(var k=-1;k<=7;k+=1)if(!(S+k<=-1||st<=S+k))for(var V=-1;V<=7;V+=1)E+V<=-1||st<=E+V||(D[S+k][E+V]=0<=k&&k<=6&&(V==0||V==6)||0<=V&&V<=6&&(k==0||k==6)||2<=k&&k<=4&&2<=V&&V<=4)},p=function(){for(var S=8;S<st-8;S+=1)D[S][6]??(D[S][6]=S%2==0);for(var E=8;E<st-8;E+=1)D[6][E]??(D[6][E]=E%2==0)},x=function(){for(var S=Ot.getPatternPosition(Y),E=0;E<S.length;E+=1)for(var k=0;k<S.length;k+=1){var V=S[E],N=S[k];if(D[V][N]==null)for(var q=-2;q<=2;q+=1)for(var ht=-2;ht<=2;ht+=1)D[V+q][N+ht]=q==-2||q==2||ht==-2||ht==2||q==0&&ht==0}},C=function(S){for(var E=Ot.getBCHTypeNumber(Y),k=0;k<18;k+=1){var V=!S&&(E>>k&1)==1;D[Math.floor(k/3)][k%3+st-8-3]=V}for(k=0;k<18;k+=1)V=!S&&(E>>k&1)==1,D[k%3+st-8-3][Math.floor(k/3)]=V},A=function(S,E){for(var k=$<<3|E,V=Ot.getBCHTypeInfo(k),N=0;N<15;N+=1){var q=!S&&(V>>N&1)==1;N<6?D[N][8]=q:N<8?D[N+1][8]=q:D[st-15+N][8]=q}for(N=0;N<15;N+=1)q=!S&&(V>>N&1)==1,N<8?D[8][st-N-1]=q:N<9?D[8][15-N-1+1]=q:D[8][15-N-1]=q;D[st-8][8]=!S},I=function(S,E){for(var k=-1,V=st-1,N=7,q=0,ht=Ot.getMaskFunction(E),U=st-1;U>0;U-=2)for(U==6&&(U-=1);;){for(var pt=0;pt<2;pt+=1)if(D[V][U-pt]==null){var ut=!1;q<S.length&&(ut=(S[q]>>>N&1)==1),ht(V,U-pt)&&(ut=!ut),D[V][U-pt]=ut,(N-=1)==-1&&(q+=1,N=7)}if((V+=k)<0||st<=V){V-=k,k=-k;break}}},P=function(S,E,k){for(var V=We.getRSBlocks(S,E),N=Se(),q=0;q<k.length;q+=1){var ht=k[q];N.put(ht.getMode(),4),N.put(ht.getLength(),Ot.getLengthInBits(ht.getMode(),S)),ht.write(N)}var U=0;for(q=0;q<V.length;q+=1)U+=V[q].dataCount;if(N.getLengthInBits()>8*U)throw"code length overflow. ("+N.getLengthInBits()+">"+8*U+")";for(N.getLengthInBits()+4<=8*U&&N.put(0,4);N.getLengthInBits()%8!=0;)N.putBit(!1);for(;!(N.getLengthInBits()>=8*U||(N.put(236,8),N.getLengthInBits()>=8*U));)N.put(17,8);return(function(pt,ut){for(var gt=0,kt=0,mt=0,wt=new Array(ut.length),ft=new Array(ut.length),xt=0;xt<ut.length;xt+=1){var Ut=ut[xt].dataCount,Bt=ut[xt].totalCount-Ut;kt=Math.max(kt,Ut),mt=Math.max(mt,Bt),wt[xt]=new Array(Ut);for(var Ct=0;Ct<wt[xt].length;Ct+=1)wt[xt][Ct]=255&pt.getBuffer()[Ct+gt];gt+=Ut;var Dt=Ot.getErrorCorrectPolynomial(Bt),Ft=Jt(wt[xt],Dt.getLength()-1).mod(Dt);for(ft[xt]=new Array(Dt.getLength()-1),Ct=0;Ct<ft[xt].length;Ct+=1){var Ht=Ct+Ft.getLength()-ft[xt].length;ft[xt][Ct]=Ht>=0?Ft.getAt(Ht):0}}var Nt=0;for(Ct=0;Ct<ut.length;Ct+=1)Nt+=ut[Ct].totalCount;var qt=new Array(Nt),re=0;for(Ct=0;Ct<kt;Ct+=1)for(xt=0;xt<ut.length;xt+=1)Ct<wt[xt].length&&(qt[re]=wt[xt][Ct],re+=1);for(Ct=0;Ct<mt;Ct+=1)for(xt=0;xt<ut.length;xt+=1)Ct<ft[xt].length&&(qt[re]=ft[xt][Ct],re+=1);return qt})(N,V)};Z.addData=function(S,E){var k=null;switch(E=E||"Byte"){case"Numeric":k=Ge(S);break;case"Alphanumeric":k=$e(S);break;case"Byte":k=ve(S);break;case"Kanji":k=_e(S);break;default:throw"mode:"+E}rt.push(k),ot=null},Z.isDark=function(S,E){if(S<0||st<=S||E<0||st<=E)throw S+","+E;return D[S][E]},Z.getModuleCount=function(){return st},Z.make=function(){if(Y<1){for(var S=1;S<40;S++){for(var E=We.getRSBlocks(S,$),k=Se(),V=0;V<rt.length;V++){var N=rt[V];k.put(N.getMode(),4),k.put(N.getLength(),Ot.getLengthInBits(N.getMode(),S)),N.write(k)}var q=0;for(V=0;V<E.length;V++)q+=E[V].dataCount;if(k.getLengthInBits()<=8*q)break}Y=S}zt(!1,(function(){for(var ht=0,U=0,pt=0;pt<8;pt+=1){zt(!0,pt);var ut=Ot.getLostPoint(Z);(pt==0||ht>ut)&&(ht=ut,U=pt)}return U})())},Z.createTableTag=function(S,E){S=S||2;var k="";k+='<table style="',k+=" border-width: 0px; border-style: none;",k+=" border-collapse: collapse;",k+=" padding: 0px; margin: "+(E=E===void 0?4*S:E)+"px;",k+='">',k+="<tbody>";for(var V=0;V<Z.getModuleCount();V+=1){k+="<tr>";for(var N=0;N<Z.getModuleCount();N+=1)k+='<td style="',k+=" border-width: 0px; border-style: none;",k+=" border-collapse: collapse;",k+=" padding: 0px; margin: 0px;",k+=" width: "+S+"px;",k+=" height: "+S+"px;",k+=" background-color: ",k+=Z.isDark(V,N)?"#000000":"#ffffff",k+=";",k+='"/>';k+="</tr>"}return(k+="</tbody>")+"</table>"},Z.createSvgTag=function(S,E,k,V){var N={};typeof arguments[0]=="object"&&(S=(N=arguments[0]).cellSize,E=N.margin,k=N.alt,V=N.title),S=S||2,E=E===void 0?4*S:E,(k=typeof k=="string"?{text:k}:k||{}).text=k.text||null,k.id=k.text?k.id||"qrcode-description":null,(V=typeof V=="string"?{text:V}:V||{}).text=V.text||null,V.id=V.text?V.id||"qrcode-title":null;var q,ht,U,pt,ut=Z.getModuleCount()*S+2*E,gt="";for(pt="l"+S+",0 0,"+S+" -"+S+",0 0,-"+S+"z ",gt+='<svg version="1.1" xmlns="http://www.w3.org/2000/svg"',gt+=N.scalable?"":' width="'+ut+'px" height="'+ut+'px"',gt+=' viewBox="0 0 '+ut+" "+ut+'" ',gt+=' preserveAspectRatio="xMinYMin meet"',gt+=V.text||k.text?' role="img" aria-labelledby="'+j([V.id,k.id].join(" ").trim())+'"':"",gt+=">",gt+=V.text?'<title id="'+j(V.id)+'">'+j(V.text)+"</title>":"",gt+=k.text?'<description id="'+j(k.id)+'">'+j(k.text)+"</description>":"",gt+='<rect width="100%" height="100%" fill="white" cx="0" cy="0"/>',gt+='<path d="',ht=0;ht<Z.getModuleCount();ht+=1)for(U=ht*S+E,q=0;q<Z.getModuleCount();q+=1)Z.isDark(ht,q)&&(gt+="M"+(q*S+E)+","+U+pt);return(gt+='" stroke="transparent" fill="black"/>')+"</svg>"},Z.createDataURL=function(S,E){S=S||2,E=E===void 0?4*S:E;var k=Z.getModuleCount()*S+2*E,V=E,N=k-E;return Oe(k,k,(function(q,ht){if(V<=q&&q<N&&V<=ht&&ht<N){var U=Math.floor((q-V)/S),pt=Math.floor((ht-V)/S);return Z.isDark(pt,U)?0:1}return 1}))},Z.createImgTag=function(S,E,k){S=S||2,E=E===void 0?4*S:E;var V=Z.getModuleCount()*S+2*E,N="";return N+="<img",N+=' src="',N+=Z.createDataURL(S,E),N+='"',N+=' width="',N+=V,N+='"',N+=' height="',N+=V,N+='"',k&&(N+=' alt="',N+=j(k),N+='"'),N+"/>"};var j=function(S){for(var E="",k=0;k<S.length;k+=1){var V=S.charAt(k);switch(V){case"<":E+="&lt;";break;case">":E+="&gt;";break;case"&":E+="&amp;";break;case'"':E+="&quot;";break;default:E+=V}}return E};return Z.createASCII=function(S,E){if((S=S||1)<2)return(function(wt){wt=wt===void 0?2:wt;var ft,xt,Ut,Bt,Ct,Dt=1*Z.getModuleCount()+2*wt,Ft=wt,Ht=Dt-wt,Nt={"██":"█","█ ":"▀"," █":"▄","  ":" "},qt={"██":"▀","█ ":"▀"," █":" ","  ":" "},re="";for(ft=0;ft<Dt;ft+=2){for(Ut=Math.floor((ft-Ft)/1),Bt=Math.floor((ft+1-Ft)/1),xt=0;xt<Dt;xt+=1)Ct="█",Ft<=xt&&xt<Ht&&Ft<=ft&&ft<Ht&&Z.isDark(Ut,Math.floor((xt-Ft)/1))&&(Ct=" "),Ft<=xt&&xt<Ht&&Ft<=ft+1&&ft+1<Ht&&Z.isDark(Bt,Math.floor((xt-Ft)/1))?Ct+=" ":Ct+="█",re+=wt<1&&ft+1>=Ht?qt[Ct]:Nt[Ct];re+=`
`}return Dt%2&&wt>0?re.substring(0,re.length-Dt-1)+Array(Dt+1).join("▀"):re.substring(0,re.length-1)})(E);S-=1,E=E===void 0?2*S:E;var k,V,N,q,ht=Z.getModuleCount()*S+2*E,U=E,pt=ht-E,ut=Array(S+1).join("██"),gt=Array(S+1).join("  "),kt="",mt="";for(k=0;k<ht;k+=1){for(N=Math.floor((k-U)/S),mt="",V=0;V<ht;V+=1)q=1,U<=V&&V<pt&&U<=k&&k<pt&&Z.isDark(N,Math.floor((V-U)/S))&&(q=0),mt+=q?ut:gt;for(N=0;N<S;N+=1)kt+=mt+`
`}return kt.substring(0,kt.length-1)},Z.renderTo2dContext=function(S,E){E=E||2;for(var k=Z.getModuleCount(),V=0;V<k;V++)for(var N=0;N<k;N++)S.fillStyle=Z.isDark(V,N)?"black":"white",S.fillRect(V*E,N*E,E,E)},Z};he.stringToBytes=(he.stringToBytesFuncs={default:function(et){for(var tt=[],Y=0;Y<et.length;Y+=1){var $=et.charCodeAt(Y);tt.push(255&$)}return tt}}).default,he.createStringToBytes=function(et,tt){var Y=(function(){for(var D=$t(et),st=function(){var p=D.read();if(p==-1)throw"eof";return p},ot=0,rt={};;){var Z=D.read();if(Z==-1)break;var zt=st(),H=st()<<8|st();rt[String.fromCharCode(Z<<8|zt)]=H,ot+=1}if(ot!=tt)throw ot+" != "+tt;return rt})(),$=63;return function(D){for(var st=[],ot=0;ot<D.length;ot+=1){var rt=D.charCodeAt(ot);if(rt<128)st.push(rt);else{var Z=Y[D.charAt(ot)];typeof Z=="number"?(255&Z)==Z?st.push(Z):(st.push(Z>>>8),st.push(255&Z)):st.push($)}}return st}};var Wt,oe,Zt,It,Vt,ye={L:1,M:0,Q:3,H:2},Ot=(Wt=[[],[6,18],[6,22],[6,26],[6,30],[6,34],[6,22,38],[6,24,42],[6,26,46],[6,28,50],[6,30,54],[6,32,58],[6,34,62],[6,26,46,66],[6,26,48,70],[6,26,50,74],[6,30,54,78],[6,30,56,82],[6,30,58,86],[6,34,62,90],[6,28,50,72,94],[6,26,50,74,98],[6,30,54,78,102],[6,28,54,80,106],[6,32,58,84,110],[6,30,58,86,114],[6,34,62,90,118],[6,26,50,74,98,122],[6,30,54,78,102,126],[6,26,52,78,104,130],[6,30,56,82,108,134],[6,34,60,86,112,138],[6,30,58,86,114,142],[6,34,62,90,118,146],[6,30,54,78,102,126,150],[6,24,50,76,102,128,154],[6,28,54,80,106,132,158],[6,32,58,84,110,136,162],[6,26,54,82,110,138,166],[6,30,58,86,114,142,170]],oe=1335,Zt=7973,Vt=function(et){for(var tt=0;et!=0;)tt+=1,et>>>=1;return tt},(It={}).getBCHTypeInfo=function(et){for(var tt=et<<10;Vt(tt)-Vt(oe)>=0;)tt^=oe<<Vt(tt)-Vt(oe);return 21522^(et<<10|tt)},It.getBCHTypeNumber=function(et){for(var tt=et<<12;Vt(tt)-Vt(Zt)>=0;)tt^=Zt<<Vt(tt)-Vt(Zt);return et<<12|tt},It.getPatternPosition=function(et){return Wt[et-1]},It.getMaskFunction=function(et){switch(et){case 0:return function(tt,Y){return(tt+Y)%2==0};case 1:return function(tt,Y){return tt%2==0};case 2:return function(tt,Y){return Y%3==0};case 3:return function(tt,Y){return(tt+Y)%3==0};case 4:return function(tt,Y){return(Math.floor(tt/2)+Math.floor(Y/3))%2==0};case 5:return function(tt,Y){return tt*Y%2+tt*Y%3==0};case 6:return function(tt,Y){return(tt*Y%2+tt*Y%3)%2==0};case 7:return function(tt,Y){return(tt*Y%3+(tt+Y)%2)%2==0};default:throw"bad maskPattern:"+et}},It.getErrorCorrectPolynomial=function(et){for(var tt=Jt([1],0),Y=0;Y<et;Y+=1)tt=tt.multiply(Jt([1,Pt.gexp(Y)],0));return tt},It.getLengthInBits=function(et,tt){if(1<=tt&&tt<10)switch(et){case 1:return 10;case 2:return 9;case 4:case 8:return 8;default:throw"mode:"+et}else if(tt<27)switch(et){case 1:return 12;case 2:return 11;case 4:return 16;case 8:return 10;default:throw"mode:"+et}else{if(!(tt<41))throw"type:"+tt;switch(et){case 1:return 14;case 2:return 13;case 4:return 16;case 8:return 12;default:throw"mode:"+et}}},It.getLostPoint=function(et){for(var tt=et.getModuleCount(),Y=0,$=0;$<tt;$+=1)for(var D=0;D<tt;D+=1){for(var st=0,ot=et.isDark($,D),rt=-1;rt<=1;rt+=1)if(!($+rt<0||tt<=$+rt))for(var Z=-1;Z<=1;Z+=1)D+Z<0||tt<=D+Z||rt==0&&Z==0||ot==et.isDark($+rt,D+Z)&&(st+=1);st>5&&(Y+=3+st-5)}for($=0;$<tt-1;$+=1)for(D=0;D<tt-1;D+=1){var zt=0;et.isDark($,D)&&(zt+=1),et.isDark($+1,D)&&(zt+=1),et.isDark($,D+1)&&(zt+=1),et.isDark($+1,D+1)&&(zt+=1),zt!=0&&zt!=4||(Y+=3)}for($=0;$<tt;$+=1)for(D=0;D<tt-6;D+=1)et.isDark($,D)&&!et.isDark($,D+1)&&et.isDark($,D+2)&&et.isDark($,D+3)&&et.isDark($,D+4)&&!et.isDark($,D+5)&&et.isDark($,D+6)&&(Y+=40);for(D=0;D<tt;D+=1)for($=0;$<tt-6;$+=1)et.isDark($,D)&&!et.isDark($+1,D)&&et.isDark($+2,D)&&et.isDark($+3,D)&&et.isDark($+4,D)&&!et.isDark($+5,D)&&et.isDark($+6,D)&&(Y+=40);var H=0;for(D=0;D<tt;D+=1)for($=0;$<tt;$+=1)et.isDark($,D)&&(H+=1);return Y+Math.abs(100*H/tt/tt-50)/5*10},It),Pt=(function(){for(var et=new Array(256),tt=new Array(256),Y=0;Y<8;Y+=1)et[Y]=1<<Y;for(Y=8;Y<256;Y+=1)et[Y]=et[Y-4]^et[Y-5]^et[Y-6]^et[Y-8];for(Y=0;Y<255;Y+=1)tt[et[Y]]=Y;return{glog:function($){if($<1)throw"glog("+$+")";return tt[$]},gexp:function($){for(;$<0;)$+=255;for(;$>=256;)$-=255;return et[$]}}})();function Jt(et,tt){if(et.length===void 0)throw et.length+"/"+tt;var Y=(function(){for(var D=0;D<et.length&&et[D]==0;)D+=1;for(var st=new Array(et.length-D+tt),ot=0;ot<et.length-D;ot+=1)st[ot]=et[ot+D];return st})(),$={getAt:function(D){return Y[D]},getLength:function(){return Y.length},multiply:function(D){for(var st=new Array($.getLength()+D.getLength()-1),ot=0;ot<$.getLength();ot+=1)for(var rt=0;rt<D.getLength();rt+=1)st[ot+rt]^=Pt.gexp(Pt.glog($.getAt(ot))+Pt.glog(D.getAt(rt)));return Jt(st,0)},mod:function(D){if($.getLength()-D.getLength()<0)return $;for(var st=Pt.glog($.getAt(0))-Pt.glog(D.getAt(0)),ot=new Array($.getLength()),rt=0;rt<$.getLength();rt+=1)ot[rt]=$.getAt(rt);for(rt=0;rt<D.getLength();rt+=1)ot[rt]^=Pt.gexp(Pt.glog(D.getAt(rt))+st);return Jt(ot,0).mod(D)}};return $}var We=(function(){var et=[[1,26,19],[1,26,16],[1,26,13],[1,26,9],[1,44,34],[1,44,28],[1,44,22],[1,44,16],[1,70,55],[1,70,44],[2,35,17],[2,35,13],[1,100,80],[2,50,32],[2,50,24],[4,25,9],[1,134,108],[2,67,43],[2,33,15,2,34,16],[2,33,11,2,34,12],[2,86,68],[4,43,27],[4,43,19],[4,43,15],[2,98,78],[4,49,31],[2,32,14,4,33,15],[4,39,13,1,40,14],[2,121,97],[2,60,38,2,61,39],[4,40,18,2,41,19],[4,40,14,2,41,15],[2,146,116],[3,58,36,2,59,37],[4,36,16,4,37,17],[4,36,12,4,37,13],[2,86,68,2,87,69],[4,69,43,1,70,44],[6,43,19,2,44,20],[6,43,15,2,44,16],[4,101,81],[1,80,50,4,81,51],[4,50,22,4,51,23],[3,36,12,8,37,13],[2,116,92,2,117,93],[6,58,36,2,59,37],[4,46,20,6,47,21],[7,42,14,4,43,15],[4,133,107],[8,59,37,1,60,38],[8,44,20,4,45,21],[12,33,11,4,34,12],[3,145,115,1,146,116],[4,64,40,5,65,41],[11,36,16,5,37,17],[11,36,12,5,37,13],[5,109,87,1,110,88],[5,65,41,5,66,42],[5,54,24,7,55,25],[11,36,12,7,37,13],[5,122,98,1,123,99],[7,73,45,3,74,46],[15,43,19,2,44,20],[3,45,15,13,46,16],[1,135,107,5,136,108],[10,74,46,1,75,47],[1,50,22,15,51,23],[2,42,14,17,43,15],[5,150,120,1,151,121],[9,69,43,4,70,44],[17,50,22,1,51,23],[2,42,14,19,43,15],[3,141,113,4,142,114],[3,70,44,11,71,45],[17,47,21,4,48,22],[9,39,13,16,40,14],[3,135,107,5,136,108],[3,67,41,13,68,42],[15,54,24,5,55,25],[15,43,15,10,44,16],[4,144,116,4,145,117],[17,68,42],[17,50,22,6,51,23],[19,46,16,6,47,17],[2,139,111,7,140,112],[17,74,46],[7,54,24,16,55,25],[34,37,13],[4,151,121,5,152,122],[4,75,47,14,76,48],[11,54,24,14,55,25],[16,45,15,14,46,16],[6,147,117,4,148,118],[6,73,45,14,74,46],[11,54,24,16,55,25],[30,46,16,2,47,17],[8,132,106,4,133,107],[8,75,47,13,76,48],[7,54,24,22,55,25],[22,45,15,13,46,16],[10,142,114,2,143,115],[19,74,46,4,75,47],[28,50,22,6,51,23],[33,46,16,4,47,17],[8,152,122,4,153,123],[22,73,45,3,74,46],[8,53,23,26,54,24],[12,45,15,28,46,16],[3,147,117,10,148,118],[3,73,45,23,74,46],[4,54,24,31,55,25],[11,45,15,31,46,16],[7,146,116,7,147,117],[21,73,45,7,74,46],[1,53,23,37,54,24],[19,45,15,26,46,16],[5,145,115,10,146,116],[19,75,47,10,76,48],[15,54,24,25,55,25],[23,45,15,25,46,16],[13,145,115,3,146,116],[2,74,46,29,75,47],[42,54,24,1,55,25],[23,45,15,28,46,16],[17,145,115],[10,74,46,23,75,47],[10,54,24,35,55,25],[19,45,15,35,46,16],[17,145,115,1,146,116],[14,74,46,21,75,47],[29,54,24,19,55,25],[11,45,15,46,46,16],[13,145,115,6,146,116],[14,74,46,23,75,47],[44,54,24,7,55,25],[59,46,16,1,47,17],[12,151,121,7,152,122],[12,75,47,26,76,48],[39,54,24,14,55,25],[22,45,15,41,46,16],[6,151,121,14,152,122],[6,75,47,34,76,48],[46,54,24,10,55,25],[2,45,15,64,46,16],[17,152,122,4,153,123],[29,74,46,14,75,47],[49,54,24,10,55,25],[24,45,15,46,46,16],[4,152,122,18,153,123],[13,74,46,32,75,47],[48,54,24,14,55,25],[42,45,15,32,46,16],[20,147,117,4,148,118],[40,75,47,7,76,48],[43,54,24,22,55,25],[10,45,15,67,46,16],[19,148,118,6,149,119],[18,75,47,31,76,48],[34,54,24,34,55,25],[20,45,15,61,46,16]],tt=function(Y,$){var D={};return D.totalCount=Y,D.dataCount=$,D};return{getRSBlocks:function(Y,$){var D=(function(x,C){switch(C){case ye.L:return et[4*(x-1)+0];case ye.M:return et[4*(x-1)+1];case ye.Q:return et[4*(x-1)+2];case ye.H:return et[4*(x-1)+3];default:return}})(Y,$);if(D===void 0)throw"bad rs block @ typeNumber:"+Y+"/errorCorrectionLevel:"+$;for(var st=D.length/3,ot=[],rt=0;rt<st;rt+=1)for(var Z=D[3*rt+0],zt=D[3*rt+1],H=D[3*rt+2],p=0;p<Z;p+=1)ot.push(tt(zt,H));return ot}}})(),Se=function(){var et=[],tt=0,Y={getBuffer:function(){return et},getAt:function($){return(et[Math.floor($/8)]>>>7-$%8&1)==1},put:function($,D){for(var st=0;st<D;st+=1)Y.putBit(($>>>D-st-1&1)==1)},getLengthInBits:function(){return tt},putBit:function($){var D=Math.floor(tt/8);et.length<=D&&et.push(0),$&&(et[D]|=128>>>tt%8),tt+=1}};return Y},Ge=function(et){var tt=et,Y={getMode:function(){return 1},getLength:function(st){return tt.length},write:function(st){for(var ot=tt,rt=0;rt+2<ot.length;)st.put($(ot.substring(rt,rt+3)),10),rt+=3;rt<ot.length&&(ot.length-rt==1?st.put($(ot.substring(rt,rt+1)),4):ot.length-rt==2&&st.put($(ot.substring(rt,rt+2)),7))}},$=function(st){for(var ot=0,rt=0;rt<st.length;rt+=1)ot=10*ot+D(st.charAt(rt));return ot},D=function(st){if("0"<=st&&st<="9")return st.charCodeAt(0)-48;throw"illegal char :"+st};return Y},$e=function(et){var tt=et,Y={getMode:function(){return 2},getLength:function(D){return tt.length},write:function(D){for(var st=tt,ot=0;ot+1<st.length;)D.put(45*$(st.charAt(ot))+$(st.charAt(ot+1)),11),ot+=2;ot<st.length&&D.put($(st.charAt(ot)),6)}},$=function(D){if("0"<=D&&D<="9")return D.charCodeAt(0)-48;if("A"<=D&&D<="Z")return D.charCodeAt(0)-65+10;switch(D){case" ":return 36;case"$":return 37;case"%":return 38;case"*":return 39;case"+":return 40;case"-":return 41;case".":return 42;case"/":return 43;case":":return 44;default:throw"illegal char :"+D}};return Y},ve=function(et){var tt=he.stringToBytes(et);return{getMode:function(){return 4},getLength:function(Y){return tt.length},write:function(Y){for(var $=0;$<tt.length;$+=1)Y.put(tt[$],8)}}},_e=function(et){var tt=he.stringToBytesFuncs.SJIS;if(!tt)throw"sjis not supported.";(function($,D){var st=tt("友");if(st.length!=2||(st[0]<<8|st[1])!=38726)throw"sjis not supported."})();var Y=tt(et);return{getMode:function(){return 8},getLength:function($){return~~(Y.length/2)},write:function($){for(var D=Y,st=0;st+1<D.length;){var ot=(255&D[st])<<8|255&D[st+1];if(33088<=ot&&ot<=40956)ot-=33088;else{if(!(57408<=ot&&ot<=60351))throw"illegal char at "+(st+1)+"/"+ot;ot-=49472}ot=192*(ot>>>8&255)+(255&ot),$.put(ot,13),st+=2}if(st<D.length)throw"illegal char at "+(st+1)}}},Je=function(){var et=[],tt={writeByte:function(Y){et.push(255&Y)},writeShort:function(Y){tt.writeByte(Y),tt.writeByte(Y>>>8)},writeBytes:function(Y,$,D){$=$||0,D=D||Y.length;for(var st=0;st<D;st+=1)tt.writeByte(Y[st+$])},writeString:function(Y){for(var $=0;$<Y.length;$+=1)tt.writeByte(Y.charCodeAt($))},toByteArray:function(){return et},toString:function(){var Y="";Y+="[";for(var $=0;$<et.length;$+=1)$>0&&(Y+=","),Y+=et[$];return Y+"]"}};return tt},$t=function(et){var tt=et,Y=0,$=0,D=0,st={read:function(){for(;D<8;){if(Y>=tt.length){if(D==0)return-1;throw"unexpected end of file./"+D}var rt=tt.charAt(Y);if(Y+=1,rt=="=")return D=0,-1;rt.match(/^\s$/)||($=$<<6|ot(rt.charCodeAt(0)),D+=6)}var Z=$>>>D-8&255;return D-=8,Z}},ot=function(rt){if(65<=rt&&rt<=90)return rt-65;if(97<=rt&&rt<=122)return rt-97+26;if(48<=rt&&rt<=57)return rt-48+52;if(rt==43)return 62;if(rt==47)return 63;throw"c:"+rt};return st},Oe=function(et,tt,Y){for(var $=(function(H,p){var x=H,C=p,A=new Array(H*p),I={setPixel:function(S,E,k){A[E*x+S]=k},write:function(S){S.writeString("GIF87a"),S.writeShort(x),S.writeShort(C),S.writeByte(128),S.writeByte(0),S.writeByte(0),S.writeByte(0),S.writeByte(0),S.writeByte(0),S.writeByte(255),S.writeByte(255),S.writeByte(255),S.writeString(","),S.writeShort(0),S.writeShort(0),S.writeShort(x),S.writeShort(C),S.writeByte(0);var E=P(2);S.writeByte(2);for(var k=0;E.length-k>255;)S.writeByte(255),S.writeBytes(E,k,255),k+=255;S.writeByte(E.length-k),S.writeBytes(E,k,E.length-k),S.writeByte(0),S.writeString(";")}},P=function(S){for(var E=1<<S,k=1+(1<<S),V=S+1,N=j(),q=0;q<E;q+=1)N.add(String.fromCharCode(q));N.add(String.fromCharCode(E)),N.add(String.fromCharCode(k));var ht,U,pt,ut=Je(),gt=(ht=ut,U=0,pt=0,{write:function(ft,xt){if(ft>>>xt)throw"length over";for(;U+xt>=8;)ht.writeByte(255&(ft<<U|pt)),xt-=8-U,ft>>>=8-U,pt=0,U=0;pt|=ft<<U,U+=xt},flush:function(){U>0&&ht.writeByte(pt)}});gt.write(E,V);var kt=0,mt=String.fromCharCode(A[kt]);for(kt+=1;kt<A.length;){var wt=String.fromCharCode(A[kt]);kt+=1,N.contains(mt+wt)?mt+=wt:(gt.write(N.indexOf(mt),V),N.size()<4095&&(N.size()==1<<V&&(V+=1),N.add(mt+wt)),mt=wt)}return gt.write(N.indexOf(mt),V),gt.write(k,V),gt.flush(),ut.toByteArray()},j=function(){var S={},E=0,k={add:function(V){if(k.contains(V))throw"dup key:"+V;S[V]=E,E+=1},size:function(){return E},indexOf:function(V){return S[V]},contains:function(V){return S[V]!==void 0}};return k};return I})(et,tt),D=0;D<tt;D+=1)for(var st=0;st<et;st+=1)$.setPixel(st,D,Y(st,D));var ot=Je();$.write(ot);for(var rt=(function(){var H=0,p=0,x=0,C="",A={},I=function(j){C+=String.fromCharCode(P(63&j))},P=function(j){if(!(j<0)){if(j<26)return 65+j;if(j<52)return j-26+97;if(j<62)return j-52+48;if(j==62)return 43;if(j==63)return 47}throw"n:"+j};return A.writeByte=function(j){for(H=H<<8|255&j,p+=8,x+=1;p>=6;)I(H>>>p-6),p-=6},A.flush=function(){if(p>0&&(I(H<<6-p),H=0,p=0),x%3!=0)for(var j=3-x%3,S=0;S<j;S+=1)C+="="},A.toString=function(){return C},A})(),Z=ot.toByteArray(),zt=0;zt<Z.length;zt+=1)rt.writeByte(Z[zt]);return rt.flush(),"data:image/gif;base64,"+rt};return he})();ue.stringToBytesFuncs["UTF-8"]=function(he){return(function(Wt){for(var oe=[],Zt=0;Zt<Wt.length;Zt++){var It=Wt.charCodeAt(Zt);It<128?oe.push(It):It<2048?oe.push(192|It>>6,128|63&It):It<55296||It>=57344?oe.push(224|It>>12,128|It>>6&63,128|63&It):(Zt++,It=65536+((1023&It)<<10|1023&Wt.charCodeAt(Zt)),oe.push(240|It>>18,128|It>>12&63,128|It>>6&63,128|63&It))}return oe})(he)},(Me=typeof(ie=function(){return ue})=="function"?ie.apply(Et,[]):ie)===void 0||(Tt.exports=Me)},676:(Tt,Et,ie)=>{"use strict";ie.d(Et,{default:()=>zt});var Me=function(){return(Me=Object.assign||function(H){for(var p,x=1,C=arguments.length;x<C;x++)for(var A in p=arguments[x])Object.prototype.hasOwnProperty.call(p,A)&&(H[A]=p[A]);return H}).apply(this,arguments)},ue=function(){for(var H=0,p=0,x=arguments.length;p<x;p++)H+=arguments[p].length;var C=Array(H),A=0;for(p=0;p<x;p++)for(var I=arguments[p],P=0,j=I.length;P<j;P++,A++)C[A]=I[P];return C},he=function(H){return!!H&&typeof H=="object"&&!Array.isArray(H)};function Wt(H){for(var p=[],x=1;x<arguments.length;x++)p[x-1]=arguments[x];if(!p.length)return H;var C=p.shift();return C!==void 0&&he(H)&&he(C)?(H=Me({},H),Object.keys(C).forEach((function(A){var I=H[A],P=C[A];Array.isArray(I)&&Array.isArray(P)?H[A]=P:he(I)&&he(P)?H[A]=Wt(Object.assign({},I),P):H[A]=P})),Wt.apply(void 0,ue([H],p))):H}function oe(H,p){var x=document.createElement("a");x.download=p,x.href=H,document.body.appendChild(x),x.click(),document.body.removeChild(x)}function Zt(H){return p=this,x=void 0,A=function(){return(function(I,P){var j,S,E,k,V={label:0,sent:function(){if(1&E[0])throw E[1];return E[1]},trys:[],ops:[]};return k={next:N(0),throw:N(1),return:N(2)},typeof Symbol=="function"&&(k[Symbol.iterator]=function(){return this}),k;function N(q){return function(ht){return(function(U){if(j)throw new TypeError("Generator is already executing.");for(;V;)try{if(j=1,S&&(E=2&U[0]?S.return:U[0]?S.throw||((E=S.return)&&E.call(S),0):S.next)&&!(E=E.call(S,U[1])).done)return E;switch(S=0,E&&(U=[2&U[0],E.value]),U[0]){case 0:case 1:E=U;break;case 4:return V.label++,{value:U[1],done:!1};case 5:V.label++,S=U[1],U=[0];continue;case 7:U=V.ops.pop(),V.trys.pop();continue;default:if(!((E=(E=V.trys).length>0&&E[E.length-1])||U[0]!==6&&U[0]!==2)){V=0;continue}if(U[0]===3&&(!E||U[1]>E[0]&&U[1]<E[3])){V.label=U[1];break}if(U[0]===6&&V.label<E[1]){V.label=E[1],E=U;break}if(E&&V.label<E[2]){V.label=E[2],V.ops.push(U);break}E[2]&&V.ops.pop(),V.trys.pop();continue}U=P.call(I,V)}catch(pt){U=[6,pt],S=0}finally{j=E=0}if(5&U[0])throw U[1];return{value:U[0]?U[1]:void 0,done:!0}})([q,ht])}}})(this,(function(I){return[2,new Promise((function(P){var j=new XMLHttpRequest;j.onload=function(){var S=new FileReader;S.onloadend=function(){P(S.result)},S.readAsDataURL(j.response)},j.open("GET",H),j.responseType="blob",j.send()}))]}))},new((C=void 0)||(C=Promise))((function(I,P){function j(k){try{E(A.next(k))}catch(V){P(V)}}function S(k){try{E(A.throw(k))}catch(V){P(V)}}function E(k){var V;k.done?I(k.value):(V=k.value,V instanceof C?V:new C((function(N){N(V)}))).then(j,S)}E((A=A.apply(p,x||[])).next())}));var p,x,C,A}const It={L:.07,M:.15,Q:.25,H:.3};var Vt=function(){return(Vt=Object.assign||function(H){for(var p,x=1,C=arguments.length;x<C;x++)for(var A in p=arguments[x])Object.prototype.hasOwnProperty.call(p,A)&&(H[A]=p[A]);return H}).apply(this,arguments)};const ye=(function(){function H(p){var x=p.svg,C=p.type;this._svg=x,this._type=C}return H.prototype.draw=function(p,x,C,A){var I;switch(this._type){case"dots":I=this._drawDot;break;case"classy":I=this._drawClassy;break;case"classy-rounded":I=this._drawClassyRounded;break;case"rounded":I=this._drawRounded;break;case"extra-rounded":I=this._drawExtraRounded;break;default:I=this._drawSquare}I.call(this,{x:p,y:x,size:C,getNeighbor:A})},H.prototype._rotateFigure=function(p){var x,C=p.x,A=p.y,I=p.size,P=p.rotation,j=P===void 0?0:P,S=C+I/2,E=A+I/2;(0,p.draw)(),(x=this._element)===null||x===void 0||x.setAttribute("transform","rotate("+180*j/Math.PI+","+S+","+E+")")},H.prototype._basicDot=function(p){var x=this,C=p.size,A=p.x,I=p.y;this._rotateFigure(Vt(Vt({},p),{draw:function(){x._element=document.createElementNS("http://www.w3.org/2000/svg","circle"),x._element.setAttribute("cx",String(A+C/2)),x._element.setAttribute("cy",String(I+C/2)),x._element.setAttribute("r",String(C/2))}}))},H.prototype._basicSquare=function(p){var x=this,C=p.size,A=p.x,I=p.y;this._rotateFigure(Vt(Vt({},p),{draw:function(){x._element=document.createElementNS("http://www.w3.org/2000/svg","rect"),x._element.setAttribute("x",String(A)),x._element.setAttribute("y",String(I)),x._element.setAttribute("width",String(C)),x._element.setAttribute("height",String(C))}}))},H.prototype._basicSideRounded=function(p){var x=this,C=p.size,A=p.x,I=p.y;this._rotateFigure(Vt(Vt({},p),{draw:function(){x._element=document.createElementNS("http://www.w3.org/2000/svg","path"),x._element.setAttribute("d","M "+A+" "+I+"v "+C+"h "+C/2+"a "+C/2+" "+C/2+", 0, 0, 0, 0 "+-C)}}))},H.prototype._basicCornerRounded=function(p){var x=this,C=p.size,A=p.x,I=p.y;this._rotateFigure(Vt(Vt({},p),{draw:function(){x._element=document.createElementNS("http://www.w3.org/2000/svg","path"),x._element.setAttribute("d","M "+A+" "+I+"v "+C+"h "+C+"v "+-C/2+"a "+C/2+" "+C/2+", 0, 0, 0, "+-C/2+" "+-C/2)}}))},H.prototype._basicCornerExtraRounded=function(p){var x=this,C=p.size,A=p.x,I=p.y;this._rotateFigure(Vt(Vt({},p),{draw:function(){x._element=document.createElementNS("http://www.w3.org/2000/svg","path"),x._element.setAttribute("d","M "+A+" "+I+"v "+C+"h "+C+"a "+C+" "+C+", 0, 0, 0, "+-C+" "+-C)}}))},H.prototype._basicCornersRounded=function(p){var x=this,C=p.size,A=p.x,I=p.y;this._rotateFigure(Vt(Vt({},p),{draw:function(){x._element=document.createElementNS("http://www.w3.org/2000/svg","path"),x._element.setAttribute("d","M "+A+" "+I+"v "+C/2+"a "+C/2+" "+C/2+", 0, 0, 0, "+C/2+" "+C/2+"h "+C/2+"v "+-C/2+"a "+C/2+" "+C/2+", 0, 0, 0, "+-C/2+" "+-C/2)}}))},H.prototype._drawDot=function(p){var x=p.x,C=p.y,A=p.size;this._basicDot({x,y:C,size:A,rotation:0})},H.prototype._drawSquare=function(p){var x=p.x,C=p.y,A=p.size;this._basicSquare({x,y:C,size:A,rotation:0})},H.prototype._drawRounded=function(p){var x=p.x,C=p.y,A=p.size,I=p.getNeighbor,P=I?+I(-1,0):0,j=I?+I(1,0):0,S=I?+I(0,-1):0,E=I?+I(0,1):0,k=P+j+S+E;if(k!==0)if(k>2||P&&j||S&&E)this._basicSquare({x,y:C,size:A,rotation:0});else{if(k===2){var V=0;P&&S?V=Math.PI/2:S&&j?V=Math.PI:j&&E&&(V=-Math.PI/2),this._basicCornerRounded({x,y:C,size:A,rotation:V});return}if(k===1)return V=0,S?V=Math.PI/2:j?V=Math.PI:E&&(V=-Math.PI/2),void this._basicSideRounded({x,y:C,size:A,rotation:V})}else this._basicDot({x,y:C,size:A,rotation:0})},H.prototype._drawExtraRounded=function(p){var x=p.x,C=p.y,A=p.size,I=p.getNeighbor,P=I?+I(-1,0):0,j=I?+I(1,0):0,S=I?+I(0,-1):0,E=I?+I(0,1):0,k=P+j+S+E;if(k!==0)if(k>2||P&&j||S&&E)this._basicSquare({x,y:C,size:A,rotation:0});else{if(k===2){var V=0;P&&S?V=Math.PI/2:S&&j?V=Math.PI:j&&E&&(V=-Math.PI/2),this._basicCornerExtraRounded({x,y:C,size:A,rotation:V});return}if(k===1)return V=0,S?V=Math.PI/2:j?V=Math.PI:E&&(V=-Math.PI/2),void this._basicSideRounded({x,y:C,size:A,rotation:V})}else this._basicDot({x,y:C,size:A,rotation:0})},H.prototype._drawClassy=function(p){var x=p.x,C=p.y,A=p.size,I=p.getNeighbor,P=I?+I(-1,0):0,j=I?+I(1,0):0,S=I?+I(0,-1):0,E=I?+I(0,1):0;P+j+S+E!==0?P||S?j||E?this._basicSquare({x,y:C,size:A,rotation:0}):this._basicCornerRounded({x,y:C,size:A,rotation:Math.PI/2}):this._basicCornerRounded({x,y:C,size:A,rotation:-Math.PI/2}):this._basicCornersRounded({x,y:C,size:A,rotation:Math.PI/2})},H.prototype._drawClassyRounded=function(p){var x=p.x,C=p.y,A=p.size,I=p.getNeighbor,P=I?+I(-1,0):0,j=I?+I(1,0):0,S=I?+I(0,-1):0,E=I?+I(0,1):0;P+j+S+E!==0?P||S?j||E?this._basicSquare({x,y:C,size:A,rotation:0}):this._basicCornerExtraRounded({x,y:C,size:A,rotation:Math.PI/2}):this._basicCornerExtraRounded({x,y:C,size:A,rotation:-Math.PI/2}):this._basicCornersRounded({x,y:C,size:A,rotation:Math.PI/2})},H})();var Ot=function(){return(Ot=Object.assign||function(H){for(var p,x=1,C=arguments.length;x<C;x++)for(var A in p=arguments[x])Object.prototype.hasOwnProperty.call(p,A)&&(H[A]=p[A]);return H}).apply(this,arguments)};const Pt=(function(){function H(p){var x=p.svg,C=p.type;this._svg=x,this._type=C}return H.prototype.draw=function(p,x,C,A){var I;switch(this._type){case"square":I=this._drawSquare;break;case"extra-rounded":I=this._drawExtraRounded;break;default:I=this._drawDot}I.call(this,{x:p,y:x,size:C,rotation:A})},H.prototype._rotateFigure=function(p){var x,C=p.x,A=p.y,I=p.size,P=p.rotation,j=P===void 0?0:P,S=C+I/2,E=A+I/2;(0,p.draw)(),(x=this._element)===null||x===void 0||x.setAttribute("transform","rotate("+180*j/Math.PI+","+S+","+E+")")},H.prototype._basicDot=function(p){var x=this,C=p.size,A=p.x,I=p.y,P=C/7;this._rotateFigure(Ot(Ot({},p),{draw:function(){x._element=document.createElementNS("http://www.w3.org/2000/svg","path"),x._element.setAttribute("clip-rule","evenodd"),x._element.setAttribute("d","M "+(A+C/2)+" "+I+"a "+C/2+" "+C/2+" 0 1 0 0.1 0zm 0 "+P+"a "+(C/2-P)+" "+(C/2-P)+" 0 1 1 -0.1 0Z")}}))},H.prototype._basicSquare=function(p){var x=this,C=p.size,A=p.x,I=p.y,P=C/7;this._rotateFigure(Ot(Ot({},p),{draw:function(){x._element=document.createElementNS("http://www.w3.org/2000/svg","path"),x._element.setAttribute("clip-rule","evenodd"),x._element.setAttribute("d","M "+A+" "+I+"v "+C+"h "+C+"v "+-C+"zM "+(A+P)+" "+(I+P)+"h "+(C-2*P)+"v "+(C-2*P)+"h "+(2*P-C)+"z")}}))},H.prototype._basicExtraRounded=function(p){var x=this,C=p.size,A=p.x,I=p.y,P=C/7;this._rotateFigure(Ot(Ot({},p),{draw:function(){x._element=document.createElementNS("http://www.w3.org/2000/svg","path"),x._element.setAttribute("clip-rule","evenodd"),x._element.setAttribute("d","M "+A+" "+(I+2.5*P)+"v "+2*P+"a "+2.5*P+" "+2.5*P+", 0, 0, 0, "+2.5*P+" "+2.5*P+"h "+2*P+"a "+2.5*P+" "+2.5*P+", 0, 0, 0, "+2.5*P+" "+2.5*-P+"v "+-2*P+"a "+2.5*P+" "+2.5*P+", 0, 0, 0, "+2.5*-P+" "+2.5*-P+"h "+-2*P+"a "+2.5*P+" "+2.5*P+", 0, 0, 0, "+2.5*-P+" "+2.5*P+"M "+(A+2.5*P)+" "+(I+P)+"h "+2*P+"a "+1.5*P+" "+1.5*P+", 0, 0, 1, "+1.5*P+" "+1.5*P+"v "+2*P+"a "+1.5*P+" "+1.5*P+", 0, 0, 1, "+1.5*-P+" "+1.5*P+"h "+-2*P+"a "+1.5*P+" "+1.5*P+", 0, 0, 1, "+1.5*-P+" "+1.5*-P+"v "+-2*P+"a "+1.5*P+" "+1.5*P+", 0, 0, 1, "+1.5*P+" "+1.5*-P)}}))},H.prototype._drawDot=function(p){var x=p.x,C=p.y,A=p.size,I=p.rotation;this._basicDot({x,y:C,size:A,rotation:I})},H.prototype._drawSquare=function(p){var x=p.x,C=p.y,A=p.size,I=p.rotation;this._basicSquare({x,y:C,size:A,rotation:I})},H.prototype._drawExtraRounded=function(p){var x=p.x,C=p.y,A=p.size,I=p.rotation;this._basicExtraRounded({x,y:C,size:A,rotation:I})},H})();var Jt=function(){return(Jt=Object.assign||function(H){for(var p,x=1,C=arguments.length;x<C;x++)for(var A in p=arguments[x])Object.prototype.hasOwnProperty.call(p,A)&&(H[A]=p[A]);return H}).apply(this,arguments)};const We=(function(){function H(p){var x=p.svg,C=p.type;this._svg=x,this._type=C}return H.prototype.draw=function(p,x,C,A){var I;this._type==="square"?I=this._drawSquare:I=this._drawDot,I.call(this,{x:p,y:x,size:C,rotation:A})},H.prototype._rotateFigure=function(p){var x,C=p.x,A=p.y,I=p.size,P=p.rotation,j=P===void 0?0:P,S=C+I/2,E=A+I/2;(0,p.draw)(),(x=this._element)===null||x===void 0||x.setAttribute("transform","rotate("+180*j/Math.PI+","+S+","+E+")")},H.prototype._basicDot=function(p){var x=this,C=p.size,A=p.x,I=p.y;this._rotateFigure(Jt(Jt({},p),{draw:function(){x._element=document.createElementNS("http://www.w3.org/2000/svg","circle"),x._element.setAttribute("cx",String(A+C/2)),x._element.setAttribute("cy",String(I+C/2)),x._element.setAttribute("r",String(C/2))}}))},H.prototype._basicSquare=function(p){var x=this,C=p.size,A=p.x,I=p.y;this._rotateFigure(Jt(Jt({},p),{draw:function(){x._element=document.createElementNS("http://www.w3.org/2000/svg","rect"),x._element.setAttribute("x",String(A)),x._element.setAttribute("y",String(I)),x._element.setAttribute("width",String(C)),x._element.setAttribute("height",String(C))}}))},H.prototype._drawDot=function(p){var x=p.x,C=p.y,A=p.size,I=p.rotation;this._basicDot({x,y:C,size:A,rotation:I})},H.prototype._drawSquare=function(p){var x=p.x,C=p.y,A=p.size,I=p.rotation;this._basicSquare({x,y:C,size:A,rotation:I})},H})(),Se="circle";var Ge=function(H,p,x,C){return new(x||(x=Promise))((function(A,I){function P(E){try{S(C.next(E))}catch(k){I(k)}}function j(E){try{S(C.throw(E))}catch(k){I(k)}}function S(E){var k;E.done?A(E.value):(k=E.value,k instanceof x?k:new x((function(V){V(k)}))).then(P,j)}S((C=C.apply(H,p||[])).next())}))},$e=function(H,p){var x,C,A,I,P={label:0,sent:function(){if(1&A[0])throw A[1];return A[1]},trys:[],ops:[]};return I={next:j(0),throw:j(1),return:j(2)},typeof Symbol=="function"&&(I[Symbol.iterator]=function(){return this}),I;function j(S){return function(E){return(function(k){if(x)throw new TypeError("Generator is already executing.");for(;P;)try{if(x=1,C&&(A=2&k[0]?C.return:k[0]?C.throw||((A=C.return)&&A.call(C),0):C.next)&&!(A=A.call(C,k[1])).done)return A;switch(C=0,A&&(k=[2&k[0],A.value]),k[0]){case 0:case 1:A=k;break;case 4:return P.label++,{value:k[1],done:!1};case 5:P.label++,C=k[1],k=[0];continue;case 7:k=P.ops.pop(),P.trys.pop();continue;default:if(!((A=(A=P.trys).length>0&&A[A.length-1])||k[0]!==6&&k[0]!==2)){P=0;continue}if(k[0]===3&&(!A||k[1]>A[0]&&k[1]<A[3])){P.label=k[1];break}if(k[0]===6&&P.label<A[1]){P.label=A[1],A=k;break}if(A&&P.label<A[2]){P.label=A[2],P.ops.push(k);break}A[2]&&P.ops.pop(),P.trys.pop();continue}k=p.call(H,P)}catch(V){k=[6,V],C=0}finally{x=A=0}if(5&k[0])throw k[1];return{value:k[0]?k[1]:void 0,done:!0}})([S,E])}}},ve=[[1,1,1,1,1,1,1],[1,0,0,0,0,0,1],[1,0,0,0,0,0,1],[1,0,0,0,0,0,1],[1,0,0,0,0,0,1],[1,0,0,0,0,0,1],[1,1,1,1,1,1,1]],_e=[[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[0,0,1,1,1,0,0],[0,0,1,1,1,0,0],[0,0,1,1,1,0,0],[0,0,0,0,0,0,0],[0,0,0,0,0,0,0]];const Je=(function(){function H(p){this._element=document.createElementNS("http://www.w3.org/2000/svg","svg"),this._element.setAttribute("width",String(p.width)),this._element.setAttribute("height",String(p.height)),this._defs=document.createElementNS("http://www.w3.org/2000/svg","defs"),this._element.appendChild(this._defs),this._options=p}return Object.defineProperty(H.prototype,"width",{get:function(){return this._options.width},enumerable:!1,configurable:!0}),Object.defineProperty(H.prototype,"height",{get:function(){return this._options.height},enumerable:!1,configurable:!0}),H.prototype.getElement=function(){return this._element},H.prototype.drawQR=function(p){return Ge(this,void 0,void 0,(function(){var x,C,A,I,P,j,S,E,k,V,N=this;return $e(this,(function(q){switch(q.label){case 0:return x=p.getModuleCount(),C=Math.min(this._options.width,this._options.height)-2*this._options.margin,A=this._options.shape===Se?C/Math.sqrt(2):C,I=Math.floor(A/x),P={hideXDots:0,hideYDots:0,width:0,height:0},this._qr=p,this._options.image?[4,this.loadImage()]:[3,2];case 1:if(q.sent(),!this._image)return[2];j=this._options,S=j.imageOptions,E=j.qrOptions,k=S.imageSize*It[E.errorCorrectionLevel],V=Math.floor(k*x*x),P=(function(ht){var U=ht.originalHeight,pt=ht.originalWidth,ut=ht.maxHiddenDots,gt=ht.maxHiddenAxisDots,kt=ht.dotSize,mt={x:0,y:0},wt={x:0,y:0};if(U<=0||pt<=0||ut<=0||kt<=0)return{height:0,width:0,hideYDots:0,hideXDots:0};var ft=U/pt;return mt.x=Math.floor(Math.sqrt(ut/ft)),mt.x<=0&&(mt.x=1),gt&&gt<mt.x&&(mt.x=gt),mt.x%2==0&&mt.x--,wt.x=mt.x*kt,mt.y=1+2*Math.ceil((mt.x*ft-1)/2),wt.y=Math.round(wt.x*ft),(mt.y*mt.x>ut||gt&&gt<mt.y)&&(gt&&gt<mt.y?(mt.y=gt,mt.y%2==0&&mt.x--):mt.y-=2,wt.y=mt.y*kt,mt.x=1+2*Math.ceil((mt.y/ft-1)/2),wt.x=Math.round(wt.y/ft)),{height:wt.y,width:wt.x,hideYDots:mt.y,hideXDots:mt.x}})({originalWidth:this._image.width,originalHeight:this._image.height,maxHiddenDots:V,maxHiddenAxisDots:x-14,dotSize:I}),q.label=2;case 2:return this.drawBackground(),this.drawDots((function(ht,U){var pt,ut,gt,kt,mt,wt;return!(N._options.imageOptions.hideBackgroundDots&&ht>=(x-P.hideXDots)/2&&ht<(x+P.hideXDots)/2&&U>=(x-P.hideYDots)/2&&U<(x+P.hideYDots)/2||!((pt=ve[ht])===null||pt===void 0)&&pt[U]||!((ut=ve[ht-x+7])===null||ut===void 0)&&ut[U]||!((gt=ve[ht])===null||gt===void 0)&&gt[U-x+7]||!((kt=_e[ht])===null||kt===void 0)&&kt[U]||!((mt=_e[ht-x+7])===null||mt===void 0)&&mt[U]||!((wt=_e[ht])===null||wt===void 0)&&wt[U-x+7])})),this.drawCorners(),this._options.image?[4,this.drawImage({width:P.width,height:P.height,count:x,dotSize:I})]:[3,4];case 3:q.sent(),q.label=4;case 4:return[2]}}))}))},H.prototype.drawBackground=function(){var p,x,C,A=this._element,I=this._options;if(A){var P=(p=I.backgroundOptions)===null||p===void 0?void 0:p.gradient,j=(x=I.backgroundOptions)===null||x===void 0?void 0:x.color;if((P||j)&&this._createColor({options:P,color:j,additionalRotation:0,x:0,y:0,height:I.height,width:I.width,name:"background-color"}),(C=I.backgroundOptions)===null||C===void 0?void 0:C.round){var S=Math.min(I.width,I.height),E=document.createElementNS("http://www.w3.org/2000/svg","rect");this._backgroundClipPath=document.createElementNS("http://www.w3.org/2000/svg","clipPath"),this._backgroundClipPath.setAttribute("id","clip-path-background-color"),this._defs.appendChild(this._backgroundClipPath),E.setAttribute("x",String((I.width-S)/2)),E.setAttribute("y",String((I.height-S)/2)),E.setAttribute("width",String(S)),E.setAttribute("height",String(S)),E.setAttribute("rx",String(S/2*I.backgroundOptions.round)),this._backgroundClipPath.appendChild(E)}}},H.prototype.drawDots=function(p){var x,C,A=this;if(!this._qr)throw"QR code is not defined";var I=this._options,P=this._qr.getModuleCount();if(P>I.width||P>I.height)throw"The canvas is too small.";var j=Math.min(I.width,I.height)-2*I.margin,S=I.shape===Se?j/Math.sqrt(2):j,E=Math.floor(S/P),k=Math.floor((I.width-P*E)/2),V=Math.floor((I.height-P*E)/2),N=new ye({svg:this._element,type:I.dotsOptions.type});this._dotsClipPath=document.createElementNS("http://www.w3.org/2000/svg","clipPath"),this._dotsClipPath.setAttribute("id","clip-path-dot-color"),this._defs.appendChild(this._dotsClipPath),this._createColor({options:(x=I.dotsOptions)===null||x===void 0?void 0:x.gradient,color:I.dotsOptions.color,additionalRotation:0,x:0,y:0,height:I.height,width:I.width,name:"dot-color"});for(var q=function(Bt){for(var Ct=function(Ft){return p&&!p(Bt,Ft)?"continue":!((C=ht._qr)===null||C===void 0)&&C.isDark(Bt,Ft)?(N.draw(k+Bt*E,V+Ft*E,E,(function(Ht,Nt){return!(Bt+Ht<0||Ft+Nt<0||Bt+Ht>=P||Ft+Nt>=P)&&!(p&&!p(Bt+Ht,Ft+Nt))&&!!A._qr&&A._qr.isDark(Bt+Ht,Ft+Nt)})),void(N._element&&ht._dotsClipPath&&ht._dotsClipPath.appendChild(N._element))):"continue"},Dt=0;Dt<P;Dt++)Ct(Dt)},ht=this,U=0;U<P;U++)q(U);if(I.shape===Se){var pt=Math.floor((j/E-P)/2),ut=P+2*pt,gt=k-pt*E,kt=V-pt*E,mt=[],wt=Math.floor(ut/2);for(U=0;U<ut;U++){mt[U]=[];for(var ft=0;ft<ut;ft++)U>=pt-1&&U<=ut-pt&&ft>=pt-1&&ft<=ut-pt||Math.sqrt((U-wt)*(U-wt)+(ft-wt)*(ft-wt))>wt?mt[U][ft]=0:mt[U][ft]=this._qr.isDark(ft-2*pt<0?ft:ft>=P?ft-2*pt:ft-pt,U-2*pt<0?U:U>=P?U-2*pt:U-pt)?1:0}var xt=function(Bt){for(var Ct=function(Ft){if(!mt[Bt][Ft])return"continue";N.draw(gt+Bt*E,kt+Ft*E,E,(function(Ht,Nt){var qt;return!!(!((qt=mt[Bt+Ht])===null||qt===void 0)&&qt[Ft+Nt])})),N._element&&Ut._dotsClipPath&&Ut._dotsClipPath.appendChild(N._element)},Dt=0;Dt<ut;Dt++)Ct(Dt)},Ut=this;for(U=0;U<ut;U++)xt(U)}},H.prototype.drawCorners=function(){var p=this;if(!this._qr)throw"QR code is not defined";var x=this._element,C=this._options;if(!x)throw"Element code is not defined";var A=this._qr.getModuleCount(),I=Math.min(C.width,C.height)-2*C.margin,P=C.shape===Se?I/Math.sqrt(2):I,j=Math.floor(P/A),S=7*j,E=3*j,k=Math.floor((C.width-A*j)/2),V=Math.floor((C.height-A*j)/2);[[0,0,0],[1,0,Math.PI/2],[0,1,-Math.PI/2]].forEach((function(N){var q,ht,U,pt,ut,gt,kt,mt,wt,ft,xt,Ut,Bt=N[0],Ct=N[1],Dt=N[2],Ft=k+Bt*j*(A-7),Ht=V+Ct*j*(A-7),Nt=p._dotsClipPath,qt=p._dotsClipPath;if(((q=C.cornersSquareOptions)!==null&&q!==void 0&&q.gradient||(ht=C.cornersSquareOptions)!==null&&ht!==void 0&&ht.color)&&((Nt=document.createElementNS("http://www.w3.org/2000/svg","clipPath")).setAttribute("id","clip-path-corners-square-color-"+Bt+"-"+Ct),p._defs.appendChild(Nt),p._cornersSquareClipPath=p._cornersDotClipPath=qt=Nt,p._createColor({options:(U=C.cornersSquareOptions)===null||U===void 0?void 0:U.gradient,color:(pt=C.cornersSquareOptions)===null||pt===void 0?void 0:pt.color,additionalRotation:Dt,x:Ft,y:Ht,height:S,width:S,name:"corners-square-color-"+Bt+"-"+Ct})),(ut=C.cornersSquareOptions)===null||ut===void 0?void 0:ut.type){var re=new Pt({svg:p._element,type:C.cornersSquareOptions.type});re.draw(Ft,Ht,S,Dt),re._element&&Nt&&Nt.appendChild(re._element)}else for(var be=new ye({svg:p._element,type:C.dotsOptions.type}),ae=function(se){for(var te=function(Le){if(!(!((gt=ve[se])===null||gt===void 0)&&gt[Le]))return"continue";be.draw(Ft+se*j,Ht+Le*j,j,(function(tn,an){var Gt;return!!(!((Gt=ve[se+tn])===null||Gt===void 0)&&Gt[Le+an])})),be._element&&Nt&&Nt.appendChild(be._element)},de=0;de<ve[se].length;de++)te(de)},Fe=0;Fe<ve.length;Fe++)ae(Fe);if(((kt=C.cornersDotOptions)!==null&&kt!==void 0&&kt.gradient||(mt=C.cornersDotOptions)!==null&&mt!==void 0&&mt.color)&&((qt=document.createElementNS("http://www.w3.org/2000/svg","clipPath")).setAttribute("id","clip-path-corners-dot-color-"+Bt+"-"+Ct),p._defs.appendChild(qt),p._cornersDotClipPath=qt,p._createColor({options:(wt=C.cornersDotOptions)===null||wt===void 0?void 0:wt.gradient,color:(ft=C.cornersDotOptions)===null||ft===void 0?void 0:ft.color,additionalRotation:Dt,x:Ft+2*j,y:Ht+2*j,height:E,width:E,name:"corners-dot-color-"+Bt+"-"+Ct})),(xt=C.cornersDotOptions)===null||xt===void 0?void 0:xt.type){var qe=new We({svg:p._element,type:C.cornersDotOptions.type});qe.draw(Ft+2*j,Ht+2*j,E,Dt),qe._element&&qt&&qt.appendChild(qe._element)}else{be=new ye({svg:p._element,type:C.dotsOptions.type});var dn=function(se){for(var te=function(Le){if(!(!((Ut=_e[se])===null||Ut===void 0)&&Ut[Le]))return"continue";be.draw(Ft+se*j,Ht+Le*j,j,(function(tn,an){var Gt;return!!(!((Gt=_e[se+tn])===null||Gt===void 0)&&Gt[Le+an])})),be._element&&qt&&qt.appendChild(be._element)},de=0;de<_e[se].length;de++)te(de)};for(Fe=0;Fe<_e.length;Fe++)dn(Fe)}}))},H.prototype.loadImage=function(){var p=this;return new Promise((function(x,C){var A=p._options,I=new Image;if(!A.image)return C("Image is not defined");typeof A.imageOptions.crossOrigin=="string"&&(I.crossOrigin=A.imageOptions.crossOrigin),p._image=I,I.onload=function(){x()},I.src=A.image}))},H.prototype.drawImage=function(p){var x=p.width,C=p.height,A=p.count,I=p.dotSize;return Ge(this,void 0,void 0,(function(){var P,j,S,E,k,V,N,q,ht;return $e(this,(function(U){switch(U.label){case 0:return P=this._options,j=Math.floor((P.width-A*I)/2),S=Math.floor((P.height-A*I)/2),E=j+P.imageOptions.margin+(A*I-x)/2,k=S+P.imageOptions.margin+(A*I-C)/2,V=x-2*P.imageOptions.margin,N=C-2*P.imageOptions.margin,(q=document.createElementNS("http://www.w3.org/2000/svg","image")).setAttribute("x",String(E)),q.setAttribute("y",String(k)),q.setAttribute("width",V+"px"),q.setAttribute("height",N+"px"),[4,Zt(P.image||"")];case 1:return ht=U.sent(),q.setAttribute("href",ht||""),this._element.appendChild(q),[2]}}))}))},H.prototype._createColor=function(p){var x=p.options,C=p.color,A=p.additionalRotation,I=p.x,P=p.y,j=p.height,S=p.width,E=p.name,k=S>j?S:j,V=document.createElementNS("http://www.w3.org/2000/svg","rect");if(V.setAttribute("x",String(I)),V.setAttribute("y",String(P)),V.setAttribute("height",String(j)),V.setAttribute("width",String(S)),V.setAttribute("clip-path","url('#clip-path-"+E+"')"),x){var N;if(x.type==="radial")(N=document.createElementNS("http://www.w3.org/2000/svg","radialGradient")).setAttribute("id",E),N.setAttribute("gradientUnits","userSpaceOnUse"),N.setAttribute("fx",String(I+S/2)),N.setAttribute("fy",String(P+j/2)),N.setAttribute("cx",String(I+S/2)),N.setAttribute("cy",String(P+j/2)),N.setAttribute("r",String(k/2));else{var q=((x.rotation||0)+A)%(2*Math.PI),ht=(q+2*Math.PI)%(2*Math.PI),U=I+S/2,pt=P+j/2,ut=I+S/2,gt=P+j/2;ht>=0&&ht<=.25*Math.PI||ht>1.75*Math.PI&&ht<=2*Math.PI?(U-=S/2,pt-=j/2*Math.tan(q),ut+=S/2,gt+=j/2*Math.tan(q)):ht>.25*Math.PI&&ht<=.75*Math.PI?(pt-=j/2,U-=S/2/Math.tan(q),gt+=j/2,ut+=S/2/Math.tan(q)):ht>.75*Math.PI&&ht<=1.25*Math.PI?(U+=S/2,pt+=j/2*Math.tan(q),ut-=S/2,gt-=j/2*Math.tan(q)):ht>1.25*Math.PI&&ht<=1.75*Math.PI&&(pt+=j/2,U+=S/2/Math.tan(q),gt-=j/2,ut-=S/2/Math.tan(q)),(N=document.createElementNS("http://www.w3.org/2000/svg","linearGradient")).setAttribute("id",E),N.setAttribute("gradientUnits","userSpaceOnUse"),N.setAttribute("x1",String(Math.round(U))),N.setAttribute("y1",String(Math.round(pt))),N.setAttribute("x2",String(Math.round(ut))),N.setAttribute("y2",String(Math.round(gt)))}x.colorStops.forEach((function(kt){var mt=kt.offset,wt=kt.color,ft=document.createElementNS("http://www.w3.org/2000/svg","stop");ft.setAttribute("offset",100*mt+"%"),ft.setAttribute("stop-color",wt),N.appendChild(ft)})),V.setAttribute("fill","url('#"+E+"')"),this._defs.appendChild(N)}else C&&V.setAttribute("fill",C);this._element.appendChild(V)},H})(),$t="canvas";for(var Oe={},et=0;et<=40;et++)Oe[et]=et;const tt={type:$t,shape:"square",width:300,height:300,data:"",margin:0,qrOptions:{typeNumber:Oe[0],mode:void 0,errorCorrectionLevel:"Q"},imageOptions:{hideBackgroundDots:!0,imageSize:.4,crossOrigin:void 0,margin:0},dotsOptions:{type:"square",color:"#000"},backgroundOptions:{round:0,color:"#fff"}};var Y=function(){return(Y=Object.assign||function(H){for(var p,x=1,C=arguments.length;x<C;x++)for(var A in p=arguments[x])Object.prototype.hasOwnProperty.call(p,A)&&(H[A]=p[A]);return H}).apply(this,arguments)};function $(H){var p=Y({},H);if(!p.colorStops||!p.colorStops.length)throw"Field 'colorStops' is required in gradient";return p.rotation?p.rotation=Number(p.rotation):p.rotation=0,p.colorStops=p.colorStops.map((function(x){return Y(Y({},x),{offset:Number(x.offset)})})),p}function D(H){var p=Y({},H);return p.width=Number(p.width),p.height=Number(p.height),p.margin=Number(p.margin),p.imageOptions=Y(Y({},p.imageOptions),{hideBackgroundDots:!!p.imageOptions.hideBackgroundDots,imageSize:Number(p.imageOptions.imageSize),margin:Number(p.imageOptions.margin)}),p.margin>Math.min(p.width,p.height)&&(p.margin=Math.min(p.width,p.height)),p.dotsOptions=Y({},p.dotsOptions),p.dotsOptions.gradient&&(p.dotsOptions.gradient=$(p.dotsOptions.gradient)),p.cornersSquareOptions&&(p.cornersSquareOptions=Y({},p.cornersSquareOptions),p.cornersSquareOptions.gradient&&(p.cornersSquareOptions.gradient=$(p.cornersSquareOptions.gradient))),p.cornersDotOptions&&(p.cornersDotOptions=Y({},p.cornersDotOptions),p.cornersDotOptions.gradient&&(p.cornersDotOptions.gradient=$(p.cornersDotOptions.gradient))),p.backgroundOptions&&(p.backgroundOptions=Y({},p.backgroundOptions),p.backgroundOptions.gradient&&(p.backgroundOptions.gradient=$(p.backgroundOptions.gradient))),p}var st=ie(192),ot=ie.n(st),rt=function(H,p,x,C){return new(x||(x=Promise))((function(A,I){function P(E){try{S(C.next(E))}catch(k){I(k)}}function j(E){try{S(C.throw(E))}catch(k){I(k)}}function S(E){var k;E.done?A(E.value):(k=E.value,k instanceof x?k:new x((function(V){V(k)}))).then(P,j)}S((C=C.apply(H,p||[])).next())}))},Z=function(H,p){var x,C,A,I,P={label:0,sent:function(){if(1&A[0])throw A[1];return A[1]},trys:[],ops:[]};return I={next:j(0),throw:j(1),return:j(2)},typeof Symbol=="function"&&(I[Symbol.iterator]=function(){return this}),I;function j(S){return function(E){return(function(k){if(x)throw new TypeError("Generator is already executing.");for(;P;)try{if(x=1,C&&(A=2&k[0]?C.return:k[0]?C.throw||((A=C.return)&&A.call(C),0):C.next)&&!(A=A.call(C,k[1])).done)return A;switch(C=0,A&&(k=[2&k[0],A.value]),k[0]){case 0:case 1:A=k;break;case 4:return P.label++,{value:k[1],done:!1};case 5:P.label++,C=k[1],k=[0];continue;case 7:k=P.ops.pop(),P.trys.pop();continue;default:if(!((A=(A=P.trys).length>0&&A[A.length-1])||k[0]!==6&&k[0]!==2)){P=0;continue}if(k[0]===3&&(!A||k[1]>A[0]&&k[1]<A[3])){P.label=k[1];break}if(k[0]===6&&P.label<A[1]){P.label=A[1],A=k;break}if(A&&P.label<A[2]){P.label=A[2],P.ops.push(k);break}A[2]&&P.ops.pop(),P.trys.pop();continue}k=p.call(H,P)}catch(V){k=[6,V],C=0}finally{x=A=0}if(5&k[0])throw k[1];return{value:k[0]?k[1]:void 0,done:!0}})([S,E])}}};const zt=(function(){function H(p){this._options=p?D(Wt(tt,p)):tt,this.update()}return H._clearContainer=function(p){p&&(p.innerHTML="")},H.prototype._setupSvg=function(){var p=this;if(this._qr){var x=new Je(this._options);this._svg=x.getElement(),this._svgDrawingPromise=x.drawQR(this._qr).then((function(){var C;p._svg&&((C=p._extension)===null||C===void 0||C.call(p,x.getElement(),p._options))}))}},H.prototype._setupCanvas=function(){var p,x=this;this._qr&&(this._canvas=document.createElement("canvas"),this._canvas.width=this._options.width,this._canvas.height=this._options.height,this._setupSvg(),this._canvasDrawingPromise=(p=this._svgDrawingPromise)===null||p===void 0?void 0:p.then((function(){if(x._svg){var C=x._svg,A=new XMLSerializer().serializeToString(C),I="data:image/svg+xml;base64,"+btoa(A),P=new Image;return new Promise((function(j){P.onload=function(){var S,E;(E=(S=x._canvas)===null||S===void 0?void 0:S.getContext("2d"))===null||E===void 0||E.drawImage(P,0,0),j()},P.src=I}))}})))},H.prototype._getElement=function(p){return p===void 0&&(p="png"),rt(this,void 0,void 0,(function(){return Z(this,(function(x){switch(x.label){case 0:if(!this._qr)throw"QR code is empty";return p.toLowerCase()!=="svg"?[3,2]:(this._svg&&this._svgDrawingPromise||this._setupSvg(),[4,this._svgDrawingPromise]);case 1:return x.sent(),[2,this._svg];case 2:return this._canvas&&this._canvasDrawingPromise||this._setupCanvas(),[4,this._canvasDrawingPromise];case 3:return x.sent(),[2,this._canvas]}}))}))},H.prototype.update=function(p){H._clearContainer(this._container),this._options=p?D(Wt(this._options,p)):this._options,this._options.data&&(this._qr=ot()(this._options.qrOptions.typeNumber,this._options.qrOptions.errorCorrectionLevel),this._qr.addData(this._options.data,this._options.qrOptions.mode||(function(x){switch(!0){case/^[0-9]*$/.test(x):return"Numeric";case/^[0-9A-Z $%*+\-./:]*$/.test(x):return"Alphanumeric";default:return"Byte"}})(this._options.data)),this._qr.make(),this._options.type===$t?this._setupCanvas():this._setupSvg(),this.append(this._container))},H.prototype.append=function(p){if(p){if(typeof p.appendChild!="function")throw"Container should be a single DOM node";this._options.type===$t?this._canvas&&p.appendChild(this._canvas):this._svg&&p.appendChild(this._svg),this._container=p}},H.prototype.applyExtension=function(p){if(!p)throw"Extension function should be defined.";this._extension=p,this.update()},H.prototype.deleteExtension=function(){this._extension=void 0,this.update()},H.prototype.getRawData=function(p){return p===void 0&&(p="png"),rt(this,void 0,void 0,(function(){var x,C,A;return Z(this,(function(I){switch(I.label){case 0:if(!this._qr)throw"QR code is empty";return[4,this._getElement(p)];case 1:return(x=I.sent())?p.toLowerCase()==="svg"?(C=new XMLSerializer,A=C.serializeToString(x),[2,new Blob([`<?xml version="1.0" standalone="no"?>\r
`+A],{type:"image/svg+xml"})]):[2,new Promise((function(P){return x.toBlob(P,"image/"+p,1)}))]:[2,null]}}))}))},H.prototype.download=function(p){return rt(this,void 0,void 0,(function(){var x,C,A,I,P;return Z(this,(function(j){switch(j.label){case 0:if(!this._qr)throw"QR code is empty";return x="png",C="qr",typeof p=="string"?(x=p,console.warn("Extension is deprecated as argument for 'download' method, please pass object { name: '...', extension: '...' } as argument")):typeof p=="object"&&p!==null&&(p.name&&(C=p.name),p.extension&&(x=p.extension)),[4,this._getElement(x)];case 1:return(A=j.sent())?(x.toLowerCase()==="svg"?(I=new XMLSerializer,P=`<?xml version="1.0" standalone="no"?>\r
`+(P=I.serializeToString(A)),oe("data:image/svg+xml;charset=utf-8,"+encodeURIComponent(P),C+".svg")):oe(A.toDataURL("image/"+x),C+"."+x),[2]):[2]}}))}))},H})()}},Lt={};function At(Tt){if(Lt[Tt])return Lt[Tt].exports;var Et=Lt[Tt]={exports:{}};return vt[Tt](Et,Et.exports,At),Et.exports}return At.n=Tt=>{var Et=Tt&&Tt.__esModule?()=>Tt.default:()=>Tt;return At.d(Et,{a:Et}),Et},At.d=(Tt,Et)=>{for(var ie in Et)At.o(Et,ie)&&!At.o(Tt,ie)&&Object.defineProperty(Tt,ie,{enumerable:!0,get:Et[ie]})},At.o=(Tt,Et)=>Object.prototype.hasOwnProperty.call(Tt,Et),At(676)})().default}))})),Wi=Gn(((J,ct)=>{var bt;typeof navigator<"u"&&(function(vt,Lt){typeof bt=="function"&&bt.amd?bt(function(){return Lt(vt)}):typeof ct=="object"&&ct.exports?ct.exports=Lt(vt):(vt.lottie=Lt(vt),vt.bodymovin=vt.lottie)})(window||{},function(vt){"use strict";var Lt="http://www.w3.org/2000/svg",At="",Tt=-999999,Et=!1,ie=!0,Me="",ue,he=/^((?!chrome|android).)*safari/i.test(navigator.userAgent),Wt=Math.pow,oe=Math.sqrt,Zt=Math.floor,It=Math.min,Vt={};(function(){var t=["abs","acos","acosh","asin","asinh","atan","atanh","atan2","ceil","cbrt","expm1","clz32","cos","cosh","exp","floor","fround","hypot","imul","log","log1p","log2","log10","max","min","pow","random","round","sign","sin","sinh","sqrt","tan","tanh","trunc","E","LN10","LN2","LOG10E","LOG2E","PI","SQRT1_2","SQRT2"],e,n=t.length;for(e=0;e<n;e+=1)Vt[t[e]]=Math[t[e]]})();function ye(){return{}}Vt.random=Math.random,Vt.abs=function(t){if(typeof t=="object"&&t.length){var e=rt(t.length),n,i=t.length;for(n=0;n<i;n+=1)e[n]=Math.abs(t[n]);return e}return Math.abs(t)};var Ot=150,Pt=Math.PI/180,Jt=.5519;function We(t,e,n,i){this.type=t,this.currentTime=e,this.totalTime=n,this.direction=i<0?-1:1}function Se(t,e){this.type=t,this.direction=e<0?-1:1}function Ge(t,e,n,i){this.type=t,this.currentLoop=n,this.totalLoops=e,this.direction=i<0?-1:1}function $e(t,e,n){this.type=t,this.firstFrame=e,this.totalFrames=n}function ve(t,e){this.type=t,this.target=e}function _e(t,e){this.type="renderFrameError",this.nativeError=t,this.currentTime=e}function Je(t){this.type="configError",this.nativeError=t}var $t=(function(){var t=0;return function(){return t+=1,Me+"__lottie_element_"+t}})();function Oe(t,e,n){var i,s,r,c,M,m,T,g;switch(c=Math.floor(t*6),M=t*6-c,m=n*(1-e),T=n*(1-M*e),g=n*(1-(1-M)*e),c%6){case 0:i=n,s=g,r=m;break;case 1:i=T,s=n,r=m;break;case 2:i=m,s=n,r=g;break;case 3:i=m,s=T,r=n;break;case 4:i=g,s=m,r=n;break;case 5:i=n,s=m,r=T}return[i,s,r]}function et(t,e,n){var i=Math.max(t,e,n),s=Math.min(t,e,n),r=i-s,c,M=i===0?0:r/i,m=i/255;switch(i){case s:c=0;break;case t:c=e-n+r*(e<n?6:0),c/=6*r;break;case e:c=n-t+r*2,c/=6*r;break;case n:c=t-e+r*4,c/=6*r}return[c,M,m]}function tt(t,e){var n=et(t[0]*255,t[1]*255,t[2]*255);return n[1]+=e,n[1]>1?n[1]=1:n[1]<=0&&(n[1]=0),Oe(n[0],n[1],n[2])}function Y(t,e){var n=et(t[0]*255,t[1]*255,t[2]*255);return n[2]+=e,n[2]>1?n[2]=1:n[2]<0&&(n[2]=0),Oe(n[0],n[1],n[2])}function $(t,e){var n=et(t[0]*255,t[1]*255,t[2]*255);return n[0]+=e/360,n[0]>1?n[0]-=1:n[0]<0&&(n[0]+=1),Oe(n[0],n[1],n[2])}var D=(function(){var t=[],e,n;for(e=0;e<256;e+=1)n=e.toString(16),t[e]=n.length===1?"0"+n:n;return function(i,s,r){return i<0&&(i=0),s<0&&(s=0),r<0&&(r=0),"#"+t[i]+t[s]+t[r]}})();function st(){}st.prototype={triggerEvent:function(t,e){if(this._cbs[t])for(var n=this._cbs[t],i=0;i<n.length;i+=1)n[i](e)},addEventListener:function(t,e){return this._cbs[t]||(this._cbs[t]=[]),this._cbs[t].push(e),function(){this.removeEventListener(t,e)}.bind(this)},removeEventListener:function(t,e){if(!e)this._cbs[t]=null;else if(this._cbs[t]){for(var n=0,i=this._cbs[t].length;n<i;)this._cbs[t][n]===e&&(this._cbs[t].splice(n,1),n-=1,i-=1),n+=1;this._cbs[t].length||(this._cbs[t]=null)}}};var ot=(function(){function t(n,i){var s=0,r=[],c;switch(n){case"int16":case"uint8c":c=1;break;default:c=1.1}for(s=0;s<i;s+=1)r.push(c);return r}function e(n,i){return n==="float32"?new Float32Array(i):n==="int16"?new Int16Array(i):n==="uint8c"?new Uint8ClampedArray(i):t(n,i)}return typeof Uint8ClampedArray=="function"&&typeof Float32Array=="function"?e:t})();function rt(t){return Array.apply(null,{length:t})}function Z(t){return document.createElementNS(Lt,t)}function zt(t){return document.createElement(t)}function H(){}H.prototype={addDynamicProperty:function(t){this.dynamicProperties.indexOf(t)===-1&&(this.dynamicProperties.push(t),this.container.addDynamicProperty(this),this._isAnimated=!0)},iterateDynamicProperties:function(){this._mdf=!1;var t,e=this.dynamicProperties.length;for(t=0;t<e;t+=1)this.dynamicProperties[t].getValue(),this.dynamicProperties[t]._mdf&&(this._mdf=!0)},initDynamicPropertyContainer:function(t){this.container=t,this.dynamicProperties=[],this._mdf=!1,this._isAnimated=!1}};var p=(function(){var t={0:"source-over",1:"multiply",2:"screen",3:"overlay",4:"darken",5:"lighten",6:"color-dodge",7:"color-burn",8:"hard-light",9:"soft-light",10:"difference",11:"exclusion",12:"hue",13:"saturation",14:"color",15:"luminosity"};return function(e){return t[e]||""}})(),x={1:"butt",2:"round",3:"square"},C={1:"miter",2:"round",3:"bevel"},A=(function(){var t=Math.cos,e=Math.sin,n=Math.tan,i=Math.round;function s(){return this.props[0]=1,this.props[1]=0,this.props[2]=0,this.props[3]=0,this.props[4]=0,this.props[5]=1,this.props[6]=0,this.props[7]=0,this.props[8]=0,this.props[9]=0,this.props[10]=1,this.props[11]=0,this.props[12]=0,this.props[13]=0,this.props[14]=0,this.props[15]=1,this}function r(d){if(d===0)return this;var w=t(d),O=e(d);return this._t(w,-O,0,0,O,w,0,0,0,0,1,0,0,0,0,1)}function c(d){if(d===0)return this;var w=t(d),O=e(d);return this._t(1,0,0,0,0,w,-O,0,0,O,w,0,0,0,0,1)}function M(d){if(d===0)return this;var w=t(d),O=e(d);return this._t(w,0,O,0,0,1,0,0,-O,0,w,0,0,0,0,1)}function m(d){if(d===0)return this;var w=t(d),O=e(d);return this._t(w,-O,0,0,O,w,0,0,0,0,1,0,0,0,0,1)}function T(d,w){return this._t(1,w,d,1,0,0)}function g(d,w){return this.shear(n(d),n(w))}function R(d,w){var O=t(w),nt=e(w);return this._t(O,nt,0,0,-nt,O,0,0,0,0,1,0,0,0,0,1)._t(1,0,0,0,n(d),1,0,0,0,0,1,0,0,0,0,1)._t(O,-nt,0,0,nt,O,0,0,0,0,1,0,0,0,0,1)}function b(d,w,O){return!O&&O!==0&&(O=1),d===1&&w===1&&O===1?this:this._t(d,0,0,0,0,w,0,0,0,0,O,0,0,0,0,1)}function F(d,w,O,nt,G,_t,Mt,St,Qt,ne,pe,me,we,le,Kt,ge){return this.props[0]=d,this.props[1]=w,this.props[2]=O,this.props[3]=nt,this.props[4]=G,this.props[5]=_t,this.props[6]=Mt,this.props[7]=St,this.props[8]=Qt,this.props[9]=ne,this.props[10]=pe,this.props[11]=me,this.props[12]=we,this.props[13]=le,this.props[14]=Kt,this.props[15]=ge,this}function B(d,w,O){return O=O||0,d!==0||w!==0||O!==0?this._t(1,0,0,0,0,1,0,0,0,0,1,0,d,w,O,1):this}function y(d,w,O,nt,G,_t,Mt,St,Qt,ne,pe,me,we,le,Kt,ge){var dt=this.props;if(d===1&&w===0&&O===0&&nt===0&&G===0&&_t===1&&Mt===0&&St===0&&Qt===0&&ne===0&&pe===1&&me===0)return dt[12]=dt[12]*d+dt[15]*we,dt[13]=dt[13]*_t+dt[15]*le,dt[14]=dt[14]*pe+dt[15]*Kt,dt[15]*=ge,this._identityCalculated=!1,this;var jt=dt[0],Ie=dt[1],He=dt[2],ze=dt[3],Ee=dt[4],Be=dt[5],Ve=dt[6],fe=dt[7],Ne=dt[8],Ze=dt[9],Ce=dt[10],je=dt[11],ke=dt[12],Ke=dt[13],un=dt[14],mn=dt[15];return dt[0]=jt*d+Ie*G+He*Qt+ze*we,dt[1]=jt*w+Ie*_t+He*ne+ze*le,dt[2]=jt*O+Ie*Mt+He*pe+ze*Kt,dt[3]=jt*nt+Ie*St+He*me+ze*ge,dt[4]=Ee*d+Be*G+Ve*Qt+fe*we,dt[5]=Ee*w+Be*_t+Ve*ne+fe*le,dt[6]=Ee*O+Be*Mt+Ve*pe+fe*Kt,dt[7]=Ee*nt+Be*St+Ve*me+fe*ge,dt[8]=Ne*d+Ze*G+Ce*Qt+je*we,dt[9]=Ne*w+Ze*_t+Ce*ne+je*le,dt[10]=Ne*O+Ze*Mt+Ce*pe+je*Kt,dt[11]=Ne*nt+Ze*St+Ce*me+je*ge,dt[12]=ke*d+Ke*G+un*Qt+mn*we,dt[13]=ke*w+Ke*_t+un*ne+mn*le,dt[14]=ke*O+Ke*Mt+un*pe+mn*Kt,dt[15]=ke*nt+Ke*St+un*me+mn*ge,this._identityCalculated=!1,this}function L(){return this._identityCalculated||(this._identity=!(this.props[0]!==1||this.props[1]!==0||this.props[2]!==0||this.props[3]!==0||this.props[4]!==0||this.props[5]!==1||this.props[6]!==0||this.props[7]!==0||this.props[8]!==0||this.props[9]!==0||this.props[10]!==1||this.props[11]!==0||this.props[12]!==0||this.props[13]!==0||this.props[14]!==0||this.props[15]!==1),this._identityCalculated=!0),this._identity}function f(d){for(var w=0;w<16;){if(d.props[w]!==this.props[w])return!1;w+=1}return!0}function l(d){for(var w=0;w<16;w+=1)d.props[w]=this.props[w];return d}function a(d){for(var w=0;w<16;w+=1)this.props[w]=d[w]}function o(d,w,O){return{x:d*this.props[0]+w*this.props[4]+O*this.props[8]+this.props[12],y:d*this.props[1]+w*this.props[5]+O*this.props[9]+this.props[13],z:d*this.props[2]+w*this.props[6]+O*this.props[10]+this.props[14]}}function h(d,w,O){return d*this.props[0]+w*this.props[4]+O*this.props[8]+this.props[12]}function u(d,w,O){return d*this.props[1]+w*this.props[5]+O*this.props[9]+this.props[13]}function v(d,w,O){return d*this.props[2]+w*this.props[6]+O*this.props[10]+this.props[14]}function z(){var d=this.props[0]*this.props[5]-this.props[1]*this.props[4],w=this.props[5]/d,O=-this.props[1]/d,nt=-this.props[4]/d,G=this.props[0]/d,_t=(this.props[4]*this.props[13]-this.props[5]*this.props[12])/d,Mt=-(this.props[0]*this.props[13]-this.props[1]*this.props[12])/d,St=new A;return St.props[0]=w,St.props[1]=O,St.props[4]=nt,St.props[5]=G,St.props[12]=_t,St.props[13]=Mt,St}function Q(d){return this.getInverseMatrix().applyToPointArray(d[0],d[1],d[2]||0)}function at(d){var w,O=d.length,nt=[];for(w=0;w<O;w+=1)nt[w]=Q(d[w]);return nt}function lt(d,w,O){var nt=ot("float32",6);if(this.isIdentity())nt[0]=d[0],nt[1]=d[1],nt[2]=w[0],nt[3]=w[1],nt[4]=O[0],nt[5]=O[1];else{var G=this.props[0],_t=this.props[1],Mt=this.props[4],St=this.props[5],Qt=this.props[12],ne=this.props[13];nt[0]=d[0]*G+d[1]*Mt+Qt,nt[1]=d[0]*_t+d[1]*St+ne,nt[2]=w[0]*G+w[1]*Mt+Qt,nt[3]=w[0]*_t+w[1]*St+ne,nt[4]=O[0]*G+O[1]*Mt+Qt,nt[5]=O[0]*_t+O[1]*St+ne}return nt}function it(d,w,O){var nt;return this.isIdentity()?nt=[d,w,O]:nt=[d*this.props[0]+w*this.props[4]+O*this.props[8]+this.props[12],d*this.props[1]+w*this.props[5]+O*this.props[9]+this.props[13],d*this.props[2]+w*this.props[6]+O*this.props[10]+this.props[14]],nt}function X(d,w){if(this.isIdentity())return d+","+w;var O=this.props;return Math.round((d*O[0]+w*O[4]+O[12])*100)/100+","+Math.round((d*O[1]+w*O[5]+O[13])*100)/100}function W(){for(var d=0,w=this.props,O="matrix3d(",nt=1e4;d<16;)O+=i(w[d]*nt)/nt,O+=d===15?")":",",d+=1;return O}function K(d){var w=1e4;return d<1e-6&&d>0||d>-1e-6&&d<0?i(d*w)/w:d}function _(){var d=this.props,w=K(d[0]),O=K(d[1]),nt=K(d[4]),G=K(d[5]),_t=K(d[12]),Mt=K(d[13]);return"matrix("+w+","+O+","+nt+","+G+","+_t+","+Mt+")"}return function(){this.reset=s,this.rotate=r,this.rotateX=c,this.rotateY=M,this.rotateZ=m,this.skew=g,this.skewFromAxis=R,this.shear=T,this.scale=b,this.setTransform=F,this.translate=B,this.transform=y,this.applyToPoint=o,this.applyToX=h,this.applyToY=u,this.applyToZ=v,this.applyToPointArray=it,this.applyToTriplePoints=lt,this.applyToPointStringified=X,this.toCSS=W,this.to2dCSS=_,this.clone=l,this.cloneFromProps=a,this.equals=f,this.inversePoints=at,this.inversePoint=Q,this.getInverseMatrix=z,this._t=this.transform,this.isIdentity=L,this._identity=!0,this._identityCalculated=!1,this.props=ot("float32",16),this.reset()}})();(function(t,e){var n=this,i=256,s=6,r=52,c="random",M=e.pow(i,s),m=e.pow(2,r),T=m*2,g=i-1,R;function b(a,o,h){var u=[];o=o===!0?{entropy:!0}:o||{};var v=L(y(o.entropy?[a,l(t)]:a===null?f():a,3),u),z=new F(u),Q=function(){for(var at=z.g(s),lt=M,it=0;at<m;)at=(at+it)*i,lt*=i,it=z.g(1);for(;at>=T;)at/=2,lt/=2,it>>>=1;return(at+it)/lt};return Q.int32=function(){return z.g(4)|0},Q.quick=function(){return z.g(4)/4294967296},Q.double=Q,L(l(z.S),t),(o.pass||h||function(at,lt,it,X){return X&&(X.S&&B(X,z),at.state=function(){return B(z,{})}),it?(e[c]=at,lt):at})(Q,v,"global"in o?o.global:this==e,o.state)}e["seed"+c]=b;function F(a){var o,h=a.length,u=this,v=0,z=u.i=u.j=0,Q=u.S=[];for(h||(a=[h++]);v<i;)Q[v]=v++;for(v=0;v<i;v++)Q[v]=Q[z=g&z+a[v%h]+(o=Q[v])],Q[z]=o;u.g=function(at){for(var lt,it=0,X=u.i,W=u.j,K=u.S;at--;)lt=K[X=g&X+1],it=it*i+K[g&(K[X]=K[W=g&W+lt])+(K[W]=lt)];return u.i=X,u.j=W,it}}function B(a,o){return o.i=a.i,o.j=a.j,o.S=a.S.slice(),o}function y(a,o){var h=[],u=typeof a,v;if(o&&u=="object")for(v in a)try{h.push(y(a[v],o-1))}catch{}return h.length?h:u=="string"?a:a+"\0"}function L(a,o){for(var h=a+"",u,v=0;v<h.length;)o[g&v]=g&(u^=o[g&v]*19)+h.charCodeAt(v++);return l(o)}function f(){try{if(R)return l(R.randomBytes(i));var a=new Uint8Array(i);return(n.crypto||n.msCrypto).getRandomValues(a),l(a)}catch{var o=n.navigator,h=o&&o.plugins;return[+new Date,n,h,n.screen,l(t)]}}function l(a){return String.fromCharCode.apply(0,a)}L(e.random(),t)})([],Vt);var I=(function(){var t={};t.getBezierEasing=n;var e={};function n(l,a,o,h,u){var v=u||("bez_"+l+"_"+a+"_"+o+"_"+h).replace(/\./g,"p");if(e[v])return e[v];var z=new f([l,a,o,h]);return e[v]=z,z}var i=4,s=.001,r=1e-7,c=10,M=11,m=1/(M-1),T=typeof Float32Array=="function";function g(l,a){return 1-3*a+3*l}function R(l,a){return 3*a-6*l}function b(l){return 3*l}function F(l,a,o){return((g(a,o)*l+R(a,o))*l+b(a))*l}function B(l,a,o){return 3*g(a,o)*l*l+2*R(a,o)*l+b(a)}function y(l,a,o,h,u){var v,z,Q=0;do z=a+(o-a)/2,v=F(z,h,u)-l,v>0?o=z:a=z;while(Math.abs(v)>r&&++Q<c);return z}function L(l,a,o,h){for(var u=0;u<i;++u){var v=B(a,o,h);if(v===0)return a;var z=F(a,o,h)-l;a-=z/v}return a}function f(l){this._p=l,this._mSampleValues=T?new Float32Array(M):new Array(M),this._precomputed=!1,this.get=this.get.bind(this)}return f.prototype={get:function(l){var a=this._p[0],o=this._p[1],h=this._p[2],u=this._p[3];return this._precomputed||this._precompute(),a===o&&h===u?l:l===0?0:l===1?1:F(this._getTForX(l),o,u)},_precompute:function(){var l=this._p[0],a=this._p[1],o=this._p[2],h=this._p[3];this._precomputed=!0,(l!==a||o!==h)&&this._calcSampleValues()},_calcSampleValues:function(){for(var l=this._p[0],a=this._p[2],o=0;o<M;++o)this._mSampleValues[o]=F(o*m,l,a)},_getTForX:function(l){for(var a=this._p[0],o=this._p[2],h=this._mSampleValues,u=0,v=1,z=M-1;v!==z&&h[v]<=l;++v)u+=m;--v;var Q=(l-h[v])/(h[v+1]-h[v]),at=u+Q*m,lt=B(at,a,o);return lt>=s?L(l,at,a,o):lt===0?at:y(l,u,u+m,a,o)}},t})();(function(){for(var t=0,e=["ms","moz","webkit","o"],n=0;n<e.length&&!vt.requestAnimationFrame;++n)vt.requestAnimationFrame=vt[e[n]+"RequestAnimationFrame"],vt.cancelAnimationFrame=vt[e[n]+"CancelAnimationFrame"]||vt[e[n]+"CancelRequestAnimationFrame"];vt.requestAnimationFrame||(vt.requestAnimationFrame=function(i){var s=new Date().getTime(),r=Math.max(0,16-(s-t)),c=setTimeout(function(){i(s+r)},r);return t=s+r,c}),vt.cancelAnimationFrame||(vt.cancelAnimationFrame=function(i){clearTimeout(i)})})();function P(t,e){var n,i=t.length,s;for(n=0;n<i;n+=1){s=t[n].prototype;for(var r in s)Object.prototype.hasOwnProperty.call(s,r)&&(e.prototype[r]=s[r])}}function j(t){function e(){}return e.prototype=t,e}function S(){var t=Math;function e(b,F,B,y,L,f){var l=b*y+F*L+B*f-L*y-f*b-B*F;return l>-.001&&l<.001}function n(b,F,B,y,L,f,l,a,o){if(B===0&&f===0&&o===0)return e(b,F,y,L,l,a);var h=t.sqrt(t.pow(y-b,2)+t.pow(L-F,2)+t.pow(f-B,2)),u=t.sqrt(t.pow(l-b,2)+t.pow(a-F,2)+t.pow(o-B,2)),v=t.sqrt(t.pow(l-y,2)+t.pow(a-L,2)+t.pow(o-f,2)),z;return h>u?h>v?z=h-u-v:z=v-u-h:v>u?z=v-u-h:z=u-h-v,z>-1e-4&&z<1e-4}var i=(function(){return function(b,F,B,y){var L=Ot,f,l,a,o,h,u=0,v,z=[],Q=[],at=tn.newElement();for(a=B.length,f=0;f<L;f+=1){for(h=f/(L-1),v=0,l=0;l<a;l+=1)o=Wt(1-h,3)*b[l]+3*Wt(1-h,2)*h*B[l]+3*(1-h)*Wt(h,2)*y[l]+Wt(h,3)*F[l],z[l]=o,Q[l]!==null&&(v+=Wt(z[l]-Q[l],2)),Q[l]=z[l];v&&(v=oe(v),u+=v),at.percents[f]=h,at.lengths[f]=u}return at.addedLength=u,at}})();function s(b){var F=Le.newElement(),B=b.c,y=b.v,L=b.o,f=b.i,l,a=b._length,o=F.lengths,h=0;for(l=0;l<a-1;l+=1)o[l]=i(y[l],y[l+1],L[l],f[l+1]),h+=o[l].addedLength;return B&&a&&(o[l]=i(y[l],y[0],L[l],f[0]),h+=o[l].addedLength),F.totalLength=h,F}function r(b){this.segmentLength=0,this.points=new Array(b)}function c(b,F){this.partialLength=b,this.point=F}var M=(function(){var b={};return function(F,B,y,L){var f=(F[0]+"_"+F[1]+"_"+B[0]+"_"+B[1]+"_"+y[0]+"_"+y[1]+"_"+L[0]+"_"+L[1]).replace(/\./g,"p");if(!b[f]){var l=Ot,a,o,h,u,v,z=0,Q,at,lt=null;F.length===2&&(F[0]!==B[0]||F[1]!==B[1])&&e(F[0],F[1],B[0],B[1],F[0]+y[0],F[1]+y[1])&&e(F[0],F[1],B[0],B[1],B[0]+L[0],B[1]+L[1])&&(l=2);var it=new r(l);for(h=y.length,a=0;a<l;a+=1){for(at=rt(h),v=a/(l-1),Q=0,o=0;o<h;o+=1)u=Wt(1-v,3)*F[o]+3*Wt(1-v,2)*v*(F[o]+y[o])+3*(1-v)*Wt(v,2)*(B[o]+L[o])+Wt(v,3)*B[o],at[o]=u,lt!==null&&(Q+=Wt(at[o]-lt[o],2));Q=oe(Q),z+=Q,it.points[a]=new c(Q,at),lt=at}it.segmentLength=z,b[f]=it}return b[f]}})();function m(b,F){var B=F.percents,y=F.lengths,L=B.length,f=Zt((L-1)*b),l=b*F.addedLength,a=0;if(f===L-1||f===0||l===y[f])return B[f];for(var o=y[f]>l?-1:1,h=!0;h;)if(y[f]<=l&&y[f+1]>l?(a=(l-y[f])/(y[f+1]-y[f]),h=!1):f+=o,f<0||f>=L-1){if(f===L-1)return B[f];h=!1}return B[f]+(B[f+1]-B[f])*a}function T(b,F,B,y,L,f){var l=m(L,f),a=1-l;return[t.round((a*a*a*b[0]+(l*a*a+a*l*a+a*a*l)*B[0]+(l*l*a+a*l*l+l*a*l)*y[0]+l*l*l*F[0])*1e3)/1e3,t.round((a*a*a*b[1]+(l*a*a+a*l*a+a*a*l)*B[1]+(l*l*a+a*l*l+l*a*l)*y[1]+l*l*l*F[1])*1e3)/1e3]}var g=ot("float32",8);function R(b,F,B,y,L,f,l){L<0?L=0:L>1&&(L=1);var a=m(L,l);f=f>1?1:f;var o=m(f,l),h,u=b.length,v=1-a,z=1-o,Q=v*v*v,at=a*v*v*3,lt=a*a*v*3,it=a*a*a,X=v*v*z,W=a*v*z+v*a*z+v*v*o,K=a*a*z+v*a*o+a*v*o,_=a*a*o,d=v*z*z,w=a*z*z+v*o*z+v*z*o,O=a*o*z+v*o*o+a*z*o,nt=a*o*o,G=z*z*z,_t=o*z*z+z*o*z+z*z*o,Mt=o*o*z+z*o*o+o*z*o,St=o*o*o;for(h=0;h<u;h+=1)g[h*4]=t.round((Q*b[h]+at*B[h]+lt*y[h]+it*F[h])*1e3)/1e3,g[h*4+1]=t.round((X*b[h]+W*B[h]+K*y[h]+_*F[h])*1e3)/1e3,g[h*4+2]=t.round((d*b[h]+w*B[h]+O*y[h]+nt*F[h])*1e3)/1e3,g[h*4+3]=t.round((G*b[h]+_t*B[h]+Mt*y[h]+St*F[h])*1e3)/1e3;return g}return{getSegmentsLength:s,getNewSegment:R,getPointInSegment:T,buildBezierData:M,pointOnLine2D:e,pointOnLine3D:n}}var E=S(),k=(function(){var t=1,e=[],n,i,s={onmessage:function(){},postMessage:function(b){n({data:b})}},r={postMessage:function(b){s.onmessage({data:b})}};function c(b){if(vt.Worker&&vt.Blob&&Et){var F=new Blob(["var _workerSelf = self; self.onmessage = ",b.toString()],{type:"text/javascript"}),B=URL.createObjectURL(F);return new Worker(B)}return n=b,s}function M(){i||(i=c(function(F){function B(){function L(X,W){var K,_,d=X.length,w,O,nt,G;for(_=0;_<d;_+=1)if(K=X[_],"ks"in K&&!K.completed){if(K.completed=!0,K.tt&&(X[_-1].td=K.tt),K.hasMask){var _t=K.masksProperties;for(O=_t.length,w=0;w<O;w+=1)if(_t[w].pt.k.i)a(_t[w].pt.k);else for(G=_t[w].pt.k.length,nt=0;nt<G;nt+=1)_t[w].pt.k[nt].s&&a(_t[w].pt.k[nt].s[0]),_t[w].pt.k[nt].e&&a(_t[w].pt.k[nt].e[0])}K.ty===0?(K.layers=f(K.refId,W),L(K.layers,W)):K.ty===4?l(K.shapes):K.ty===5&&lt(K)}}function f(X,W){for(var K=0,_=W.length;K<_;){if(W[K].id===X)return W[K].layers.__used?JSON.parse(JSON.stringify(W[K].layers)):(W[K].layers.__used=!0,W[K].layers);K+=1}return null}function l(X){var W,K=X.length,_,d;for(W=K-1;W>=0;W-=1)if(X[W].ty==="sh")if(X[W].ks.k.i)a(X[W].ks.k);else for(d=X[W].ks.k.length,_=0;_<d;_+=1)X[W].ks.k[_].s&&a(X[W].ks.k[_].s[0]),X[W].ks.k[_].e&&a(X[W].ks.k[_].e[0]);else X[W].ty==="gr"&&l(X[W].it)}function a(X){var W,K=X.i.length;for(W=0;W<K;W+=1)X.i[W][0]+=X.v[W][0],X.i[W][1]+=X.v[W][1],X.o[W][0]+=X.v[W][0],X.o[W][1]+=X.v[W][1]}function o(X,W){var K=W?W.split("."):[100,100,100];return X[0]>K[0]?!0:K[0]>X[0]?!1:X[1]>K[1]?!0:K[1]>X[1]?!1:X[2]>K[2]?!0:K[2]>X[2]?!1:null}var h=(function(){var X=[4,4,14];function W(_){var d=_.t.d;_.t.d={k:[{s:d,t:0}]}}function K(_){var d,w=_.length;for(d=0;d<w;d+=1)_[d].ty===5&&W(_[d])}return function(_){if(o(X,_.v)&&(K(_.layers),_.assets)){var d,w=_.assets.length;for(d=0;d<w;d+=1)_.assets[d].layers&&K(_.assets[d].layers)}}})(),u=(function(){var X=[4,7,99];return function(W){if(W.chars&&!o(X,W.v)){var K,_=W.chars.length,d,w,O,nt;for(K=0;K<_;K+=1)if(W.chars[K].data&&W.chars[K].data.shapes)for(nt=W.chars[K].data.shapes[0].it,w=nt.length,d=0;d<w;d+=1)O=nt[d].ks.k,O.__converted||(a(nt[d].ks.k),O.__converted=!0)}}})(),v=(function(){var X=[5,7,15];function W(_){var d=_.t.p;typeof d.a=="number"&&(d.a={a:0,k:d.a}),typeof d.p=="number"&&(d.p={a:0,k:d.p}),typeof d.r=="number"&&(d.r={a:0,k:d.r})}function K(_){var d,w=_.length;for(d=0;d<w;d+=1)_[d].ty===5&&W(_[d])}return function(_){if(o(X,_.v)&&(K(_.layers),_.assets)){var d,w=_.assets.length;for(d=0;d<w;d+=1)_.assets[d].layers&&K(_.assets[d].layers)}}})(),z=(function(){var X=[4,1,9];function W(_){var d,w=_.length,O,nt;for(d=0;d<w;d+=1)if(_[d].ty==="gr")W(_[d].it);else if(_[d].ty==="fl"||_[d].ty==="st")if(_[d].c.k&&_[d].c.k[0].i)for(nt=_[d].c.k.length,O=0;O<nt;O+=1)_[d].c.k[O].s&&(_[d].c.k[O].s[0]/=255,_[d].c.k[O].s[1]/=255,_[d].c.k[O].s[2]/=255,_[d].c.k[O].s[3]/=255),_[d].c.k[O].e&&(_[d].c.k[O].e[0]/=255,_[d].c.k[O].e[1]/=255,_[d].c.k[O].e[2]/=255,_[d].c.k[O].e[3]/=255);else _[d].c.k[0]/=255,_[d].c.k[1]/=255,_[d].c.k[2]/=255,_[d].c.k[3]/=255}function K(_){var d,w=_.length;for(d=0;d<w;d+=1)_[d].ty===4&&W(_[d].shapes)}return function(_){if(o(X,_.v)&&(K(_.layers),_.assets)){var d,w=_.assets.length;for(d=0;d<w;d+=1)_.assets[d].layers&&K(_.assets[d].layers)}}})(),Q=(function(){var X=[4,4,18];function W(_){var d,w=_.length,O,nt;for(d=w-1;d>=0;d-=1)if(_[d].ty==="sh")if(_[d].ks.k.i)_[d].ks.k.c=_[d].closed;else for(nt=_[d].ks.k.length,O=0;O<nt;O+=1)_[d].ks.k[O].s&&(_[d].ks.k[O].s[0].c=_[d].closed),_[d].ks.k[O].e&&(_[d].ks.k[O].e[0].c=_[d].closed);else _[d].ty==="gr"&&W(_[d].it)}function K(_){var d,w,O=_.length,nt,G,_t,Mt;for(w=0;w<O;w+=1){if(d=_[w],d.hasMask){var St=d.masksProperties;for(G=St.length,nt=0;nt<G;nt+=1)if(St[nt].pt.k.i)St[nt].pt.k.c=St[nt].cl;else for(Mt=St[nt].pt.k.length,_t=0;_t<Mt;_t+=1)St[nt].pt.k[_t].s&&(St[nt].pt.k[_t].s[0].c=St[nt].cl),St[nt].pt.k[_t].e&&(St[nt].pt.k[_t].e[0].c=St[nt].cl)}d.ty===4&&W(d.shapes)}}return function(_){if(o(X,_.v)&&(K(_.layers),_.assets)){var d,w=_.assets.length;for(d=0;d<w;d+=1)_.assets[d].layers&&K(_.assets[d].layers)}}})();function at(X){X.__complete||(z(X),h(X),u(X),v(X),Q(X),L(X.layers,X.assets),X.__complete=!0)}function lt(X){X.t.a.length===0&&!("m"in X.t.p)&&(X.singleShape=!0)}var it={};return it.completeData=at,it.checkColors=z,it.checkChars=u,it.checkPathProperties=v,it.checkShapes=Q,it.completeLayers=L,it}if(r.dataManager||(r.dataManager=B()),r.assetLoader||(r.assetLoader=(function(){function L(l){var a=l.getResponseHeader("content-type");return a&&l.responseType==="json"&&a.indexOf("json")!==-1||l.response&&typeof l.response=="object"?l.response:l.response&&typeof l.response=="string"?JSON.parse(l.response):l.responseText?JSON.parse(l.responseText):null}function f(l,a,o,h){var u,v=new XMLHttpRequest;try{v.responseType="json"}catch{}v.onreadystatechange=function(){if(v.readyState===4)if(v.status===200)u=L(v),o(u);else try{u=L(v),o(u)}catch(z){h&&h(z)}};try{v.open("GET",l,!0)}catch{v.open("GET",a+"/"+l,!0)}v.send()}return{load:f}})()),F.data.type==="loadAnimation")r.assetLoader.load(F.data.path,F.data.fullPath,function(L){r.dataManager.completeData(L),r.postMessage({id:F.data.id,payload:L,status:"success"})},function(){r.postMessage({id:F.data.id,status:"error"})});else if(F.data.type==="complete"){var y=F.data.animation;r.dataManager.completeData(y),r.postMessage({id:F.data.id,payload:y,status:"success"})}else F.data.type==="loadData"&&r.assetLoader.load(F.data.path,F.data.fullPath,function(L){r.postMessage({id:F.data.id,payload:L,status:"success"})},function(){r.postMessage({id:F.data.id,status:"error"})})}),i.onmessage=function(b){var F=b.data,B=F.id,y=e[B];e[B]=null,F.status==="success"?y.onComplete(F.payload):y.onError&&y.onError()})}function m(b,F){t+=1;var B="processId_"+t;return e[B]={onComplete:b,onError:F},B}function T(b,F,B){M();var y=m(F,B);i.postMessage({type:"loadAnimation",path:b,fullPath:vt.location.origin+vt.location.pathname,id:y})}function g(b,F,B){M();var y=m(F,B);i.postMessage({type:"loadData",path:b,fullPath:vt.location.origin+vt.location.pathname,id:y})}function R(b,F,B){M();var y=m(F,B);i.postMessage({type:"complete",animation:b,id:y})}return{loadAnimation:T,loadData:g,completeAnimation:R}})();function V(t){for(var e=t.fStyle?t.fStyle.split(" "):[],n="normal",i="normal",s=e.length,r,c=0;c<s;c+=1)switch(r=e[c].toLowerCase(),r){case"italic":i="italic";break;case"bold":n="700";break;case"black":n="900";break;case"medium":n="500";break;case"regular":case"normal":n="400";break;case"light":case"thin":n="200"}return{style:i,weight:t.fWeight||n}}var N=(function(){var t=5e3,e={w:0,size:0,shapes:[]},n=[];n=n.concat([2304,2305,2306,2307,2362,2363,2364,2364,2366,2367,2368,2369,2370,2371,2372,2373,2374,2375,2376,2377,2378,2379,2380,2381,2382,2383,2387,2388,2389,2390,2391,2402,2403]);var i=["d83cdffb","d83cdffc","d83cdffd","d83cdffe","d83cdfff"],s=[65039,8205];function r(a){var o=a.split(","),h,u=o.length,v=[];for(h=0;h<u;h+=1)o[h]!=="sans-serif"&&o[h]!=="monospace"&&v.push(o[h]);return v.join(",")}function c(a,o){var h=zt("span");h.setAttribute("aria-hidden",!0),h.style.fontFamily=o;var u=zt("span");u.innerText="giItT1WQy@!-/#",h.style.position="absolute",h.style.left="-10000px",h.style.top="-10000px",h.style.fontSize="300px",h.style.fontVariant="normal",h.style.fontStyle="normal",h.style.fontWeight="normal",h.style.letterSpacing="0",h.appendChild(u),document.body.appendChild(h);var v=u.offsetWidth;return u.style.fontFamily=r(a)+", "+o,{node:u,w:v,parent:h}}function M(){var a,o=this.fonts.length,h,u,v=o;for(a=0;a<o;a+=1)this.fonts[a].loaded?v-=1:this.fonts[a].fOrigin==="n"||this.fonts[a].origin===0?this.fonts[a].loaded=!0:(h=this.fonts[a].monoCase.node,u=this.fonts[a].monoCase.w,h.offsetWidth!==u?(v-=1,this.fonts[a].loaded=!0):(h=this.fonts[a].sansCase.node,u=this.fonts[a].sansCase.w,h.offsetWidth!==u&&(v-=1,this.fonts[a].loaded=!0)),this.fonts[a].loaded&&(this.fonts[a].sansCase.parent.parentNode.removeChild(this.fonts[a].sansCase.parent),this.fonts[a].monoCase.parent.parentNode.removeChild(this.fonts[a].monoCase.parent)));v!==0&&Date.now()-this.initTime<t?setTimeout(this.checkLoadedFontsBinded,20):setTimeout(this.setIsLoadedBinded,10)}function m(a,o){var h=Z("text");h.style.fontSize="100px";var u=V(o);h.setAttribute("font-family",o.fFamily),h.setAttribute("font-style",u.style),h.setAttribute("font-weight",u.weight),h.textContent="1",o.fClass?(h.style.fontFamily="inherit",h.setAttribute("class",o.fClass)):h.style.fontFamily=o.fFamily,a.appendChild(h);var v=zt("canvas").getContext("2d");return v.font=o.fWeight+" "+o.fStyle+" 100px "+o.fFamily,h}function T(a,o){if(!a){this.isLoaded=!0;return}if(this.chars){this.isLoaded=!0,this.fonts=a.list;return}var h=a.list,u,v=h.length,z=v;for(u=0;u<v;u+=1){var Q=!0,at,lt;if(h[u].loaded=!1,h[u].monoCase=c(h[u].fFamily,"monospace"),h[u].sansCase=c(h[u].fFamily,"sans-serif"),!h[u].fPath)h[u].loaded=!0,z-=1;else if(h[u].fOrigin==="p"||h[u].origin===3){if(at=document.querySelectorAll('style[f-forigin="p"][f-family="'+h[u].fFamily+'"], style[f-origin="3"][f-family="'+h[u].fFamily+'"]'),at.length>0&&(Q=!1),Q){var it=zt("style");it.setAttribute("f-forigin",h[u].fOrigin),it.setAttribute("f-origin",h[u].origin),it.setAttribute("f-family",h[u].fFamily),it.type="text/css",it.innerText="@font-face {font-family: "+h[u].fFamily+"; font-style: normal; src: url('"+h[u].fPath+"');}",o.appendChild(it)}}else if(h[u].fOrigin==="g"||h[u].origin===1){for(at=document.querySelectorAll('link[f-forigin="g"], link[f-origin="1"]'),lt=0;lt<at.length;lt+=1)at[lt].href.indexOf(h[u].fPath)!==-1&&(Q=!1);if(Q){var X=zt("link");X.setAttribute("f-forigin",h[u].fOrigin),X.setAttribute("f-origin",h[u].origin),X.type="text/css",X.rel="stylesheet",X.href=h[u].fPath,document.body.appendChild(X)}}else if(h[u].fOrigin==="t"||h[u].origin===2){for(at=document.querySelectorAll('script[f-forigin="t"], script[f-origin="2"]'),lt=0;lt<at.length;lt+=1)h[u].fPath===at[lt].src&&(Q=!1);if(Q){var W=zt("link");W.setAttribute("f-forigin",h[u].fOrigin),W.setAttribute("f-origin",h[u].origin),W.setAttribute("rel","stylesheet"),W.setAttribute("href",h[u].fPath),o.appendChild(W)}}h[u].helper=m(o,h[u]),h[u].cache={},this.fonts.push(h[u])}z===0?this.isLoaded=!0:setTimeout(this.checkLoadedFonts.bind(this),100)}function g(a){if(a){this.chars||(this.chars=[]);var o,h=a.length,u,v=this.chars.length,z;for(o=0;o<h;o+=1){for(u=0,z=!1;u<v;)this.chars[u].style===a[o].style&&this.chars[u].fFamily===a[o].fFamily&&this.chars[u].ch===a[o].ch&&(z=!0),u+=1;z||(this.chars.push(a[o]),v+=1)}}}function R(a,o,h){for(var u=0,v=this.chars.length;u<v;){if(this.chars[u].ch===a&&this.chars[u].style===o&&this.chars[u].fFamily===h)return this.chars[u];u+=1}return(typeof a=="string"&&a.charCodeAt(0)!==13||!a)&&console&&console.warn&&!this._warned&&(this._warned=!0,console.warn("Missing character from exported characters list: ",a,o,h)),e}function b(a,o,h){var u=this.getFontByName(o),v=a.charCodeAt(0);if(!u.cache[v+1]){var z=u.helper;if(a===" "){z.textContent="|"+a+"|";var Q=z.getComputedTextLength();z.textContent="||";var at=z.getComputedTextLength();u.cache[v+1]=(Q-at)/100}else z.textContent=a,u.cache[v+1]=z.getComputedTextLength()/100}return u.cache[v+1]*h}function F(a){for(var o=0,h=this.fonts.length;o<h;){if(this.fonts[o].fName===a)return this.fonts[o];o+=1}return this.fonts[0]}function B(a,o){var h=a.toString(16)+o.toString(16);return i.indexOf(h)!==-1}function y(a,o){return o?a===s[0]&&o===s[1]:a===s[1]}function L(a){return n.indexOf(a)!==-1}function f(){this.isLoaded=!0}var l=function(){this.fonts=[],this.chars=null,this.typekitLoaded=0,this.isLoaded=!1,this._warned=!1,this.initTime=Date.now(),this.setIsLoadedBinded=this.setIsLoaded.bind(this),this.checkLoadedFontsBinded=this.checkLoadedFonts.bind(this)};return l.isModifier=B,l.isZeroWidthJoiner=y,l.isCombinedCharacter=L,l.prototype={addChars:g,addFonts:T,getCharData:R,getFontByName:F,measureText:b,checkLoadedFonts:M,setIsLoaded:f},l})(),q=(function(){var t=Tt,e=Math.abs;function n(y,L){var f=this.offsetTime,l;this.propType==="multidimensional"&&(l=ot("float32",this.pv.length));for(var a=L.lastIndex,o=a,h=this.keyframes.length-1,u=!0,v,z,Q;u;){if(v=this.keyframes[o],z=this.keyframes[o+1],o===h-1&&y>=z.t-f){v.h&&(v=z),a=0;break}if(z.t-f>y){a=o;break}o<h-1?o+=1:(a=0,u=!1)}Q=this.keyframesMetadata[o]||{};var at,lt,it,X,W,K,_=z.t-f,d=v.t-f,w;if(v.to){Q.bezierData||(Q.bezierData=E.buildBezierData(v.s,z.s||v.e,v.to,v.ti));var O=Q.bezierData;if(y>=_||y<d){var nt=y>=_?O.points.length-1:0;for(lt=O.points[nt].point.length,at=0;at<lt;at+=1)l[at]=O.points[nt].point[at]}else{Q.__fnct?K=Q.__fnct:(K=I.getBezierEasing(v.o.x,v.o.y,v.i.x,v.i.y,v.n).get,Q.__fnct=K),it=K((y-d)/(_-d));var G=O.segmentLength*it,_t,Mt=L.lastFrame<y&&L._lastKeyframeIndex===o?L._lastAddedLength:0;for(W=L.lastFrame<y&&L._lastKeyframeIndex===o?L._lastPoint:0,u=!0,X=O.points.length;u;){if(Mt+=O.points[W].partialLength,G===0||it===0||W===O.points.length-1){for(lt=O.points[W].point.length,at=0;at<lt;at+=1)l[at]=O.points[W].point[at];break}else if(G>=Mt&&G<Mt+O.points[W+1].partialLength){for(_t=(G-Mt)/O.points[W+1].partialLength,lt=O.points[W].point.length,at=0;at<lt;at+=1)l[at]=O.points[W].point[at]+(O.points[W+1].point[at]-O.points[W].point[at])*_t;break}W<X-1?W+=1:u=!1}L._lastPoint=W,L._lastAddedLength=Mt-O.points[W].partialLength,L._lastKeyframeIndex=o}}else{var St,Qt,ne,pe,me;if(h=v.s.length,w=z.s||v.e,this.sh&&v.h!==1)if(y>=_)l[0]=w[0],l[1]=w[1],l[2]=w[2];else if(y<=d)l[0]=v.s[0],l[1]=v.s[1],l[2]=v.s[2];else{var we=r(v.s),le=r(w),Kt=(y-d)/(_-d);s(l,i(we,le,Kt))}else for(o=0;o<h;o+=1)v.h!==1&&(y>=_?it=1:y<d?it=0:(v.o.x.constructor===Array?(Q.__fnct||(Q.__fnct=[]),Q.__fnct[o]?K=Q.__fnct[o]:(St=v.o.x[o]===void 0?v.o.x[0]:v.o.x[o],Qt=v.o.y[o]===void 0?v.o.y[0]:v.o.y[o],ne=v.i.x[o]===void 0?v.i.x[0]:v.i.x[o],pe=v.i.y[o]===void 0?v.i.y[0]:v.i.y[o],K=I.getBezierEasing(St,Qt,ne,pe).get,Q.__fnct[o]=K)):Q.__fnct?K=Q.__fnct:(St=v.o.x,Qt=v.o.y,ne=v.i.x,pe=v.i.y,K=I.getBezierEasing(St,Qt,ne,pe).get,v.keyframeMetadata=K),it=K((y-d)/(_-d)))),w=z.s||v.e,me=v.h===1?v.s[o]:v.s[o]+(w[o]-v.s[o])*it,this.propType==="multidimensional"?l[o]=me:l=me}return L.lastIndex=a,l}function i(y,L,f){var l=[],a=y[0],o=y[1],h=y[2],u=y[3],v=L[0],z=L[1],Q=L[2],at=L[3],lt,it,X,W,K;return it=a*v+o*z+h*Q+u*at,it<0&&(it=-it,v=-v,z=-z,Q=-Q,at=-at),1-it>1e-6?(lt=Math.acos(it),X=Math.sin(lt),W=Math.sin((1-f)*lt)/X,K=Math.sin(f*lt)/X):(W=1-f,K=f),l[0]=W*a+K*v,l[1]=W*o+K*z,l[2]=W*h+K*Q,l[3]=W*u+K*at,l}function s(y,L){var f=L[0],l=L[1],a=L[2],o=L[3],h=Math.atan2(2*l*o-2*f*a,1-2*l*l-2*a*a),u=Math.asin(2*f*l+2*a*o),v=Math.atan2(2*f*o-2*l*a,1-2*f*f-2*a*a);y[0]=h/Pt,y[1]=u/Pt,y[2]=v/Pt}function r(y){var L=y[0]*Pt,f=y[1]*Pt,l=y[2]*Pt,a=Math.cos(L/2),o=Math.cos(f/2),h=Math.cos(l/2),u=Math.sin(L/2),v=Math.sin(f/2),z=Math.sin(l/2),Q=a*o*h-u*v*z;return[u*v*h+a*o*z,u*o*h+a*v*z,a*v*h-u*o*z,Q]}function c(){var y=this.comp.renderedFrame-this.offsetTime,L=this.keyframes[0].t-this.offsetTime,f=this.keyframes[this.keyframes.length-1].t-this.offsetTime;if(!(y===this._caching.lastFrame||this._caching.lastFrame!==t&&(this._caching.lastFrame>=f&&y>=f||this._caching.lastFrame<L&&y<L))){this._caching.lastFrame>=y&&(this._caching._lastKeyframeIndex=-1,this._caching.lastIndex=0);var l=this.interpolateValue(y,this._caching);this.pv=l}return this._caching.lastFrame=y,this.pv}function M(y){var L;if(this.propType==="unidimensional")L=y*this.mult,e(this.v-L)>1e-5&&(this.v=L,this._mdf=!0);else for(var f=0,l=this.v.length;f<l;)L=y[f]*this.mult,e(this.v[f]-L)>1e-5&&(this.v[f]=L,this._mdf=!0),f+=1}function m(){if(!(this.elem.globalData.frameId===this.frameId||!this.effectsSequence.length)){if(this.lock){this.setVValue(this.pv);return}this.lock=!0,this._mdf=this._isFirstFrame;var y,L=this.effectsSequence.length,f=this.kf?this.pv:this.data.k;for(y=0;y<L;y+=1)f=this.effectsSequence[y](f);this.setVValue(f),this._isFirstFrame=!1,this.lock=!1,this.frameId=this.elem.globalData.frameId}}function T(y){this.effectsSequence.push(y),this.container.addDynamicProperty(this)}function g(y,L,f,l){this.propType="unidimensional",this.mult=f||1,this.data=L,this.v=f?L.k*f:L.k,this.pv=L.k,this._mdf=!1,this.elem=y,this.container=l,this.comp=y.comp,this.k=!1,this.kf=!1,this.vel=0,this.effectsSequence=[],this._isFirstFrame=!0,this.getValue=m,this.setVValue=M,this.addEffect=T}function R(y,L,f,l){this.propType="multidimensional",this.mult=f||1,this.data=L,this._mdf=!1,this.elem=y,this.container=l,this.comp=y.comp,this.k=!1,this.kf=!1,this.frameId=-1;var a,o=L.k.length;for(this.v=ot("float32",o),this.pv=ot("float32",o),this.vel=ot("float32",o),a=0;a<o;a+=1)this.v[a]=L.k[a]*this.mult,this.pv[a]=L.k[a];this._isFirstFrame=!0,this.effectsSequence=[],this.getValue=m,this.setVValue=M,this.addEffect=T}function b(y,L,f,l){this.propType="unidimensional",this.keyframes=L.k,this.keyframesMetadata=[],this.offsetTime=y.data.st,this.frameId=-1,this._caching={lastFrame:t,lastIndex:0,value:0,_lastKeyframeIndex:-1},this.k=!0,this.kf=!0,this.data=L,this.mult=f||1,this.elem=y,this.container=l,this.comp=y.comp,this.v=t,this.pv=t,this._isFirstFrame=!0,this.getValue=m,this.setVValue=M,this.interpolateValue=n,this.effectsSequence=[c.bind(this)],this.addEffect=T}function F(y,L,f,l){this.propType="multidimensional";var a,o=L.k.length,h,u,v,z;for(a=0;a<o-1;a+=1)L.k[a].to&&L.k[a].s&&L.k[a+1]&&L.k[a+1].s&&(h=L.k[a].s,u=L.k[a+1].s,v=L.k[a].to,z=L.k[a].ti,(h.length===2&&!(h[0]===u[0]&&h[1]===u[1])&&E.pointOnLine2D(h[0],h[1],u[0],u[1],h[0]+v[0],h[1]+v[1])&&E.pointOnLine2D(h[0],h[1],u[0],u[1],u[0]+z[0],u[1]+z[1])||h.length===3&&!(h[0]===u[0]&&h[1]===u[1]&&h[2]===u[2])&&E.pointOnLine3D(h[0],h[1],h[2],u[0],u[1],u[2],h[0]+v[0],h[1]+v[1],h[2]+v[2])&&E.pointOnLine3D(h[0],h[1],h[2],u[0],u[1],u[2],u[0]+z[0],u[1]+z[1],u[2]+z[2]))&&(L.k[a].to=null,L.k[a].ti=null),h[0]===u[0]&&h[1]===u[1]&&v[0]===0&&v[1]===0&&z[0]===0&&z[1]===0&&(h.length===2||h[2]===u[2]&&v[2]===0&&z[2]===0)&&(L.k[a].to=null,L.k[a].ti=null));this.effectsSequence=[c.bind(this)],this.data=L,this.keyframes=L.k,this.keyframesMetadata=[],this.offsetTime=y.data.st,this.k=!0,this.kf=!0,this._isFirstFrame=!0,this.mult=f||1,this.elem=y,this.container=l,this.comp=y.comp,this.getValue=m,this.setVValue=M,this.interpolateValue=n,this.frameId=-1;var Q=L.k[0].s.length;for(this.v=ot("float32",Q),this.pv=ot("float32",Q),a=0;a<Q;a+=1)this.v[a]=t,this.pv[a]=t;this._caching={lastFrame:t,lastIndex:0,value:ot("float32",Q)},this.addEffect=T}function B(y,L,f,l,a){var o;if(!L.k.length)o=new g(y,L,l,a);else if(typeof L.k[0]=="number")o=new R(y,L,l,a);else switch(f){case 0:o=new b(y,L,l,a);break;case 1:o=new F(y,L,l,a)}return o.effectsSequence.length&&a.addDynamicProperty(o),o}return{getProp:B}})(),ht=(function(){var t=[0,0];function e(m){var T=this._mdf;this.iterateDynamicProperties(),this._mdf=this._mdf||T,this.a&&m.translate(-this.a.v[0],-this.a.v[1],this.a.v[2]),this.s&&m.scale(this.s.v[0],this.s.v[1],this.s.v[2]),this.sk&&m.skewFromAxis(-this.sk.v,this.sa.v),this.r?m.rotate(-this.r.v):m.rotateZ(-this.rz.v).rotateY(this.ry.v).rotateX(this.rx.v).rotateZ(-this.or.v[2]).rotateY(this.or.v[1]).rotateX(this.or.v[0]),this.data.p.s?this.data.p.z?m.translate(this.px.v,this.py.v,-this.pz.v):m.translate(this.px.v,this.py.v,0):m.translate(this.p.v[0],this.p.v[1],-this.p.v[2])}function n(m){if(this.elem.globalData.frameId!==this.frameId){if(this._isDirty&&(this.precalculateMatrix(),this._isDirty=!1),this.iterateDynamicProperties(),this._mdf||m){var T;if(this.v.cloneFromProps(this.pre.props),this.appliedTransformations<1&&this.v.translate(-this.a.v[0],-this.a.v[1],this.a.v[2]),this.appliedTransformations<2&&this.v.scale(this.s.v[0],this.s.v[1],this.s.v[2]),this.sk&&this.appliedTransformations<3&&this.v.skewFromAxis(-this.sk.v,this.sa.v),this.r&&this.appliedTransformations<4?this.v.rotate(-this.r.v):!this.r&&this.appliedTransformations<4&&this.v.rotateZ(-this.rz.v).rotateY(this.ry.v).rotateX(this.rx.v).rotateZ(-this.or.v[2]).rotateY(this.or.v[1]).rotateX(this.or.v[0]),this.autoOriented){var g,R;if(T=this.elem.globalData.frameRate,this.p&&this.p.keyframes&&this.p.getValueAtTime)this.p._caching.lastFrame+this.p.offsetTime<=this.p.keyframes[0].t?(g=this.p.getValueAtTime((this.p.keyframes[0].t+.01)/T,0),R=this.p.getValueAtTime(this.p.keyframes[0].t/T,0)):this.p._caching.lastFrame+this.p.offsetTime>=this.p.keyframes[this.p.keyframes.length-1].t?(g=this.p.getValueAtTime(this.p.keyframes[this.p.keyframes.length-1].t/T,0),R=this.p.getValueAtTime((this.p.keyframes[this.p.keyframes.length-1].t-.05)/T,0)):(g=this.p.pv,R=this.p.getValueAtTime((this.p._caching.lastFrame+this.p.offsetTime-.01)/T,this.p.offsetTime));else if(this.px&&this.px.keyframes&&this.py.keyframes&&this.px.getValueAtTime&&this.py.getValueAtTime){g=[],R=[];var b=this.px,F=this.py;b._caching.lastFrame+b.offsetTime<=b.keyframes[0].t?(g[0]=b.getValueAtTime((b.keyframes[0].t+.01)/T,0),g[1]=F.getValueAtTime((F.keyframes[0].t+.01)/T,0),R[0]=b.getValueAtTime(b.keyframes[0].t/T,0),R[1]=F.getValueAtTime(F.keyframes[0].t/T,0)):b._caching.lastFrame+b.offsetTime>=b.keyframes[b.keyframes.length-1].t?(g[0]=b.getValueAtTime(b.keyframes[b.keyframes.length-1].t/T,0),g[1]=F.getValueAtTime(F.keyframes[F.keyframes.length-1].t/T,0),R[0]=b.getValueAtTime((b.keyframes[b.keyframes.length-1].t-.01)/T,0),R[1]=F.getValueAtTime((F.keyframes[F.keyframes.length-1].t-.01)/T,0)):(g=[b.pv,F.pv],R[0]=b.getValueAtTime((b._caching.lastFrame+b.offsetTime-.01)/T,b.offsetTime),R[1]=F.getValueAtTime((F._caching.lastFrame+F.offsetTime-.01)/T,F.offsetTime))}else R=t,g=R;this.v.rotate(-Math.atan2(g[1]-R[1],g[0]-R[0]))}this.data.p&&this.data.p.s?this.data.p.z?this.v.translate(this.px.v,this.py.v,-this.pz.v):this.v.translate(this.px.v,this.py.v,0):this.v.translate(this.p.v[0],this.p.v[1],-this.p.v[2])}this.frameId=this.elem.globalData.frameId}}function i(){if(!this.a.k)this.pre.translate(-this.a.v[0],-this.a.v[1],this.a.v[2]),this.appliedTransformations=1;else return;if(!this.s.effectsSequence.length)this.pre.scale(this.s.v[0],this.s.v[1],this.s.v[2]),this.appliedTransformations=2;else return;if(this.sk)if(!this.sk.effectsSequence.length&&!this.sa.effectsSequence.length)this.pre.skewFromAxis(-this.sk.v,this.sa.v),this.appliedTransformations=3;else return;this.r?this.r.effectsSequence.length||(this.pre.rotate(-this.r.v),this.appliedTransformations=4):!this.rz.effectsSequence.length&&!this.ry.effectsSequence.length&&!this.rx.effectsSequence.length&&!this.or.effectsSequence.length&&(this.pre.rotateZ(-this.rz.v).rotateY(this.ry.v).rotateX(this.rx.v).rotateZ(-this.or.v[2]).rotateY(this.or.v[1]).rotateX(this.or.v[0]),this.appliedTransformations=4)}function s(){}function r(m){this._addDynamicProperty(m),this.elem.addDynamicProperty(m),this._isDirty=!0}function c(m,T,g){if(this.elem=m,this.frameId=-1,this.propType="transform",this.data=T,this.v=new A,this.pre=new A,this.appliedTransformations=0,this.initDynamicPropertyContainer(g||m),T.p&&T.p.s?(this.px=q.getProp(m,T.p.x,0,0,this),this.py=q.getProp(m,T.p.y,0,0,this),T.p.z&&(this.pz=q.getProp(m,T.p.z,0,0,this))):this.p=q.getProp(m,T.p||{k:[0,0,0]},1,0,this),T.rx){if(this.rx=q.getProp(m,T.rx,0,Pt,this),this.ry=q.getProp(m,T.ry,0,Pt,this),this.rz=q.getProp(m,T.rz,0,Pt,this),T.or.k[0].ti){var R,b=T.or.k.length;for(R=0;R<b;R+=1)T.or.k[R].to=null,T.or.k[R].ti=null}this.or=q.getProp(m,T.or,1,Pt,this),this.or.sh=!0}else this.r=q.getProp(m,T.r||{k:0},0,Pt,this);T.sk&&(this.sk=q.getProp(m,T.sk,0,Pt,this),this.sa=q.getProp(m,T.sa,0,Pt,this)),this.a=q.getProp(m,T.a||{k:[0,0,0]},1,0,this),this.s=q.getProp(m,T.s||{k:[100,100,100]},1,.01,this),T.o?this.o=q.getProp(m,T.o,0,.01,m):this.o={_mdf:!1,v:1},this._isDirty=!0,this.dynamicProperties.length||this.getValue(!0)}c.prototype={applyToMatrix:e,getValue:n,precalculateMatrix:i,autoOrient:s},P([H],c),c.prototype.addDynamicProperty=r,c.prototype._addDynamicProperty=H.prototype.addDynamicProperty;function M(m,T,g){return new c(m,T,g)}return{getTransformProperty:M}})();function U(){this.c=!1,this._length=0,this._maxLength=8,this.v=rt(this._maxLength),this.o=rt(this._maxLength),this.i=rt(this._maxLength)}U.prototype.setPathData=function(t,e){this.c=t,this.setLength(e);for(var n=0;n<e;)this.v[n]=se.newElement(),this.o[n]=se.newElement(),this.i[n]=se.newElement(),n+=1},U.prototype.setLength=function(t){for(;this._maxLength<t;)this.doubleArrayLength();this._length=t},U.prototype.doubleArrayLength=function(){this.v=this.v.concat(rt(this._maxLength)),this.i=this.i.concat(rt(this._maxLength)),this.o=this.o.concat(rt(this._maxLength)),this._maxLength*=2},U.prototype.setXYAt=function(t,e,n,i,s){var r;switch(this._length=Math.max(this._length,i+1),this._length>=this._maxLength&&this.doubleArrayLength(),n){case"v":r=this.v;break;case"i":r=this.i;break;case"o":r=this.o;break;default:r=[]}(!r[i]||r[i]&&!s)&&(r[i]=se.newElement()),r[i][0]=t,r[i][1]=e},U.prototype.setTripleAt=function(t,e,n,i,s,r,c,M){this.setXYAt(t,e,"v",c,M),this.setXYAt(n,i,"o",c,M),this.setXYAt(s,r,"i",c,M)},U.prototype.reverse=function(){var t=new U;t.setPathData(this.c,this._length);var e=this.v,n=this.o,i=this.i,s=0;this.c&&(t.setTripleAt(e[0][0],e[0][1],i[0][0],i[0][1],n[0][0],n[0][1],0,!1),s=1);for(var r=this._length-1,c=this._length,M=s;M<c;M+=1)t.setTripleAt(e[r][0],e[r][1],i[r][0],i[r][1],n[r][0],n[r][1],M,!1),r-=1;return t};var pt=(function(){var t=-999999;function e(f,l,a){var o=a.lastIndex,h,u,v,z,Q,at,lt,it,X,W=this.keyframes;if(f<W[0].t-this.offsetTime)h=W[0].s[0],v=!0,o=0;else if(f>=W[W.length-1].t-this.offsetTime)h=W[W.length-1].s?W[W.length-1].s[0]:W[W.length-2].e[0],v=!0;else{for(var K=o,_=W.length-1,d=!0,w,O,nt;d&&(w=W[K],O=W[K+1],!(O.t-this.offsetTime>f));)K<_-1?K+=1:d=!1;if(nt=this.keyframesMetadata[K]||{},v=w.h===1,o=K,!v){if(f>=O.t-this.offsetTime)it=1;else if(f<w.t-this.offsetTime)it=0;else{var G;nt.__fnct?G=nt.__fnct:(G=I.getBezierEasing(w.o.x,w.o.y,w.i.x,w.i.y).get,nt.__fnct=G),it=G((f-(w.t-this.offsetTime))/(O.t-this.offsetTime-(w.t-this.offsetTime)))}u=O.s?O.s[0]:w.e[0]}h=w.s[0]}for(at=l._length,lt=h.i[0].length,a.lastIndex=o,z=0;z<at;z+=1)for(Q=0;Q<lt;Q+=1)X=v?h.i[z][Q]:h.i[z][Q]+(u.i[z][Q]-h.i[z][Q])*it,l.i[z][Q]=X,X=v?h.o[z][Q]:h.o[z][Q]+(u.o[z][Q]-h.o[z][Q])*it,l.o[z][Q]=X,X=v?h.v[z][Q]:h.v[z][Q]+(u.v[z][Q]-h.v[z][Q])*it,l.v[z][Q]=X}function n(){var f=this.comp.renderedFrame-this.offsetTime,l=this.keyframes[0].t-this.offsetTime,a=this.keyframes[this.keyframes.length-1].t-this.offsetTime,o=this._caching.lastFrame;return o!==t&&(o<l&&f<l||o>a&&f>a)||(this._caching.lastIndex=o<f?this._caching.lastIndex:0,this.interpolateShape(f,this.pv,this._caching)),this._caching.lastFrame=f,this.pv}function i(){this.paths=this.localShapeCollection}function s(f,l){if(f._length!==l._length||f.c!==l.c)return!1;var a,o=f._length;for(a=0;a<o;a+=1)if(f.v[a][0]!==l.v[a][0]||f.v[a][1]!==l.v[a][1]||f.o[a][0]!==l.o[a][0]||f.o[a][1]!==l.o[a][1]||f.i[a][0]!==l.i[a][0]||f.i[a][1]!==l.i[a][1])return!1;return!0}function r(f){s(this.v,f)||(this.v=te.clone(f),this.localShapeCollection.releaseShapes(),this.localShapeCollection.addShape(this.v),this._mdf=!0,this.paths=this.localShapeCollection)}function c(){if(this.elem.globalData.frameId!==this.frameId){if(!this.effectsSequence.length){this._mdf=!1;return}if(this.lock){this.setVValue(this.pv);return}this.lock=!0,this._mdf=!1;var f;this.kf?f=this.pv:this.data.ks?f=this.data.ks.k:f=this.data.pt.k;var l,a=this.effectsSequence.length;for(l=0;l<a;l+=1)f=this.effectsSequence[l](f);this.setVValue(f),this.lock=!1,this.frameId=this.elem.globalData.frameId}}function M(f,l,a){this.propType="shape",this.comp=f.comp,this.container=f,this.elem=f,this.data=l,this.k=!1,this.kf=!1,this._mdf=!1;var o=a===3?l.pt.k:l.ks.k;this.v=te.clone(o),this.pv=te.clone(this.v),this.localShapeCollection=de.newShapeCollection(),this.paths=this.localShapeCollection,this.paths.addShape(this.v),this.reset=i,this.effectsSequence=[]}function m(f){this.effectsSequence.push(f),this.container.addDynamicProperty(this)}M.prototype.interpolateShape=e,M.prototype.getValue=c,M.prototype.setVValue=r,M.prototype.addEffect=m;function T(f,l,a){this.propType="shape",this.comp=f.comp,this.elem=f,this.container=f,this.offsetTime=f.data.st,this.keyframes=a===3?l.pt.k:l.ks.k,this.keyframesMetadata=[],this.k=!0,this.kf=!0;var o=this.keyframes[0].s[0].i.length;this.v=te.newElement(),this.v.setPathData(this.keyframes[0].s[0].c,o),this.pv=te.clone(this.v),this.localShapeCollection=de.newShapeCollection(),this.paths=this.localShapeCollection,this.paths.addShape(this.v),this.lastFrame=t,this.reset=i,this._caching={lastFrame:t,lastIndex:0},this.effectsSequence=[n.bind(this)]}T.prototype.getValue=c,T.prototype.interpolateShape=e,T.prototype.setVValue=r,T.prototype.addEffect=m;var g=(function(){var f=Jt;function l(a,o){this.v=te.newElement(),this.v.setPathData(!0,4),this.localShapeCollection=de.newShapeCollection(),this.paths=this.localShapeCollection,this.localShapeCollection.addShape(this.v),this.d=o.d,this.elem=a,this.comp=a.comp,this.frameId=-1,this.initDynamicPropertyContainer(a),this.p=q.getProp(a,o.p,1,0,this),this.s=q.getProp(a,o.s,1,0,this),this.dynamicProperties.length?this.k=!0:(this.k=!1,this.convertEllToPath())}return l.prototype={reset:i,getValue:function(){this.elem.globalData.frameId!==this.frameId&&(this.frameId=this.elem.globalData.frameId,this.iterateDynamicProperties(),this._mdf&&this.convertEllToPath())},convertEllToPath:function(){var a=this.p.v[0],o=this.p.v[1],h=this.s.v[0]/2,u=this.s.v[1]/2,v=this.d!==3,z=this.v;z.v[0][0]=a,z.v[0][1]=o-u,z.v[1][0]=v?a+h:a-h,z.v[1][1]=o,z.v[2][0]=a,z.v[2][1]=o+u,z.v[3][0]=v?a-h:a+h,z.v[3][1]=o,z.i[0][0]=v?a-h*f:a+h*f,z.i[0][1]=o-u,z.i[1][0]=v?a+h:a-h,z.i[1][1]=o-u*f,z.i[2][0]=v?a+h*f:a-h*f,z.i[2][1]=o+u,z.i[3][0]=v?a-h:a+h,z.i[3][1]=o+u*f,z.o[0][0]=v?a+h*f:a-h*f,z.o[0][1]=o-u,z.o[1][0]=v?a+h:a-h,z.o[1][1]=o+u*f,z.o[2][0]=v?a-h*f:a+h*f,z.o[2][1]=o+u,z.o[3][0]=v?a-h:a+h,z.o[3][1]=o-u*f}},P([H],l),l})(),R=(function(){function f(l,a){this.v=te.newElement(),this.v.setPathData(!0,0),this.elem=l,this.comp=l.comp,this.data=a,this.frameId=-1,this.d=a.d,this.initDynamicPropertyContainer(l),a.sy===1?(this.ir=q.getProp(l,a.ir,0,0,this),this.is=q.getProp(l,a.is,0,.01,this),this.convertToPath=this.convertStarToPath):this.convertToPath=this.convertPolygonToPath,this.pt=q.getProp(l,a.pt,0,0,this),this.p=q.getProp(l,a.p,1,0,this),this.r=q.getProp(l,a.r,0,Pt,this),this.or=q.getProp(l,a.or,0,0,this),this.os=q.getProp(l,a.os,0,.01,this),this.localShapeCollection=de.newShapeCollection(),this.localShapeCollection.addShape(this.v),this.paths=this.localShapeCollection,this.dynamicProperties.length?this.k=!0:(this.k=!1,this.convertToPath())}return f.prototype={reset:i,getValue:function(){this.elem.globalData.frameId!==this.frameId&&(this.frameId=this.elem.globalData.frameId,this.iterateDynamicProperties(),this._mdf&&this.convertToPath())},convertStarToPath:function(){var l=Math.floor(this.pt.v)*2,a=Math.PI*2/l,o=!0,h=this.or.v,u=this.ir.v,v=this.os.v,z=this.is.v,Q=2*Math.PI*h/(l*2),at=2*Math.PI*u/(l*2),lt,it,X,W,K=-Math.PI/2;K+=this.r.v;var _=this.data.d===3?-1:1;for(this.v._length=0,lt=0;lt<l;lt+=1){it=o?h:u,X=o?v:z,W=o?Q:at;var d=it*Math.cos(K),w=it*Math.sin(K),O=d===0&&w===0?0:w/Math.sqrt(d*d+w*w),nt=d===0&&w===0?0:-d/Math.sqrt(d*d+w*w);d+=+this.p.v[0],w+=+this.p.v[1],this.v.setTripleAt(d,w,d-O*W*X*_,w-nt*W*X*_,d+O*W*X*_,w+nt*W*X*_,lt,!0),o=!o,K+=a*_}},convertPolygonToPath:function(){var l=Math.floor(this.pt.v),a=Math.PI*2/l,o=this.or.v,h=this.os.v,u=2*Math.PI*o/(l*4),v,z=-Math.PI*.5,Q=this.data.d===3?-1:1;for(z+=this.r.v,this.v._length=0,v=0;v<l;v+=1){var at=o*Math.cos(z),lt=o*Math.sin(z),it=at===0&&lt===0?0:lt/Math.sqrt(at*at+lt*lt),X=at===0&&lt===0?0:-at/Math.sqrt(at*at+lt*lt);at+=+this.p.v[0],lt+=+this.p.v[1],this.v.setTripleAt(at,lt,at-it*u*h*Q,lt-X*u*h*Q,at+it*u*h*Q,lt+X*u*h*Q,v,!0),z+=a*Q}this.paths.length=0,this.paths[0]=this.v}},P([H],f),f})(),b=(function(){function f(l,a){this.v=te.newElement(),this.v.c=!0,this.localShapeCollection=de.newShapeCollection(),this.localShapeCollection.addShape(this.v),this.paths=this.localShapeCollection,this.elem=l,this.comp=l.comp,this.frameId=-1,this.d=a.d,this.initDynamicPropertyContainer(l),this.p=q.getProp(l,a.p,1,0,this),this.s=q.getProp(l,a.s,1,0,this),this.r=q.getProp(l,a.r,0,0,this),this.dynamicProperties.length?this.k=!0:(this.k=!1,this.convertRectToPath())}return f.prototype={convertRectToPath:function(){var l=this.p.v[0],a=this.p.v[1],o=this.s.v[0]/2,h=this.s.v[1]/2,u=It(o,h,this.r.v),v=u*(1-Jt);this.v._length=0,this.d===2||this.d===1?(this.v.setTripleAt(l+o,a-h+u,l+o,a-h+u,l+o,a-h+v,0,!0),this.v.setTripleAt(l+o,a+h-u,l+o,a+h-v,l+o,a+h-u,1,!0),u!==0?(this.v.setTripleAt(l+o-u,a+h,l+o-u,a+h,l+o-v,a+h,2,!0),this.v.setTripleAt(l-o+u,a+h,l-o+v,a+h,l-o+u,a+h,3,!0),this.v.setTripleAt(l-o,a+h-u,l-o,a+h-u,l-o,a+h-v,4,!0),this.v.setTripleAt(l-o,a-h+u,l-o,a-h+v,l-o,a-h+u,5,!0),this.v.setTripleAt(l-o+u,a-h,l-o+u,a-h,l-o+v,a-h,6,!0),this.v.setTripleAt(l+o-u,a-h,l+o-v,a-h,l+o-u,a-h,7,!0)):(this.v.setTripleAt(l-o,a+h,l-o+v,a+h,l-o,a+h,2),this.v.setTripleAt(l-o,a-h,l-o,a-h+v,l-o,a-h,3))):(this.v.setTripleAt(l+o,a-h+u,l+o,a-h+v,l+o,a-h+u,0,!0),u!==0?(this.v.setTripleAt(l+o-u,a-h,l+o-u,a-h,l+o-v,a-h,1,!0),this.v.setTripleAt(l-o+u,a-h,l-o+v,a-h,l-o+u,a-h,2,!0),this.v.setTripleAt(l-o,a-h+u,l-o,a-h+u,l-o,a-h+v,3,!0),this.v.setTripleAt(l-o,a+h-u,l-o,a+h-v,l-o,a+h-u,4,!0),this.v.setTripleAt(l-o+u,a+h,l-o+u,a+h,l-o+v,a+h,5,!0),this.v.setTripleAt(l+o-u,a+h,l+o-v,a+h,l+o-u,a+h,6,!0),this.v.setTripleAt(l+o,a+h-u,l+o,a+h-u,l+o,a+h-v,7,!0)):(this.v.setTripleAt(l-o,a-h,l-o+v,a-h,l-o,a-h,1,!0),this.v.setTripleAt(l-o,a+h,l-o,a+h-v,l-o,a+h,2,!0),this.v.setTripleAt(l+o,a+h,l+o-v,a+h,l+o,a+h,3,!0)))},getValue:function(){this.elem.globalData.frameId!==this.frameId&&(this.frameId=this.elem.globalData.frameId,this.iterateDynamicProperties(),this._mdf&&this.convertRectToPath())},reset:i},P([H],f),f})();function F(f,l,a){var o;return a===3||a===4?(a===3?l.pt:l.ks).k.length?o=new T(f,l,a):o=new M(f,l,a):a===5?o=new b(f,l):a===6?o=new g(f,l):a===7&&(o=new R(f,l)),o.k&&f.addDynamicProperty(o),o}function B(){return M}function y(){return T}var L={};return L.getShapeProp=F,L.getConstructorFunction=B,L.getKeyframedConstructorFunction=y,L})(),ut=(function(){var t={},e={};t.registerModifier=n,t.getModifier=i;function n(s,r){e[s]||(e[s]=r)}function i(s,r,c){return new e[s](r,c)}return t})();function gt(){}gt.prototype.initModifierProperties=function(){},gt.prototype.addShapeToModifier=function(){},gt.prototype.addShape=function(t){if(!this.closed){t.sh.container.addDynamicProperty(t.sh);var e={shape:t.sh,data:t,localShapeCollection:de.newShapeCollection()};this.shapes.push(e),this.addShapeToModifier(e),this._isAnimated&&t.setAsAnimated()}},gt.prototype.init=function(t,e){this.shapes=[],this.elem=t,this.initDynamicPropertyContainer(t),this.initModifierProperties(t,e),this.frameId=Tt,this.closed=!1,this.k=!1,this.dynamicProperties.length?this.k=!0:this.getValue(!0)},gt.prototype.processKeys=function(){this.elem.globalData.frameId!==this.frameId&&(this.frameId=this.elem.globalData.frameId,this.iterateDynamicProperties())},P([H],gt);function kt(){}P([gt],kt),kt.prototype.initModifierProperties=function(t,e){this.s=q.getProp(t,e.s,0,.01,this),this.e=q.getProp(t,e.e,0,.01,this),this.o=q.getProp(t,e.o,0,0,this),this.sValue=0,this.eValue=0,this.getValue=this.processKeys,this.m=e.m,this._isAnimated=!!this.s.effectsSequence.length||!!this.e.effectsSequence.length||!!this.o.effectsSequence.length},kt.prototype.addShapeToModifier=function(t){t.pathsData=[]},kt.prototype.calculateShapeEdges=function(t,e,n,i,s){var r=[];e<=1?r.push({s:t,e}):t>=1?r.push({s:t-1,e:e-1}):(r.push({s:t,e:1}),r.push({s:0,e:e-1}));var c=[],M,m=r.length,T;for(M=0;M<m;M+=1)if(T=r[M],!(T.e*s<i||T.s*s>i+n)){var g,R;T.s*s<=i?g=0:g=(T.s*s-i)/n,T.e*s>=i+n?R=1:R=(T.e*s-i)/n,c.push([g,R])}return c.length||c.push([0,0]),c},kt.prototype.releasePathsData=function(t){var e,n=t.length;for(e=0;e<n;e+=1)Le.release(t[e]);return t.length=0,t},kt.prototype.processShapes=function(t){var e,n;if(this._mdf||t){var i=this.o.v%360/360;if(i<0&&(i+=1),this.s.v>1?e=1+i:this.s.v<0?e=0+i:e=this.s.v+i,this.e.v>1?n=1+i:this.e.v<0?n=0+i:n=this.e.v+i,e>n){var s=e;e=n,n=s}e=Math.round(e*1e4)*1e-4,n=Math.round(n*1e4)*1e-4,this.sValue=e,this.eValue=n}else e=this.sValue,n=this.eValue;var r,c,M=this.shapes.length,m,T,g,R,b,F=0;if(n===e)for(c=0;c<M;c+=1)this.shapes[c].localShapeCollection.releaseShapes(),this.shapes[c].shape._mdf=!0,this.shapes[c].shape.paths=this.shapes[c].localShapeCollection,this._mdf&&(this.shapes[c].pathsData.length=0);else if(n===1&&e===0||n===0&&e===1){if(this._mdf)for(c=0;c<M;c+=1)this.shapes[c].pathsData.length=0,this.shapes[c].shape._mdf=!0}else{var B=[],y,L;for(c=0;c<M;c+=1)if(y=this.shapes[c],!y.shape._mdf&&!this._mdf&&!t&&this.m!==2)y.shape.paths=y.localShapeCollection;else{if(r=y.shape.paths,T=r._length,b=0,!y.shape._mdf&&y.pathsData.length)b=y.totalShapeLength;else{for(g=this.releasePathsData(y.pathsData),m=0;m<T;m+=1)R=E.getSegmentsLength(r.shapes[m]),g.push(R),b+=R.totalLength;y.totalShapeLength=b,y.pathsData=g}F+=b,y.shape._mdf=!0}var f=e,l=n,a=0,o;for(c=M-1;c>=0;c-=1)if(y=this.shapes[c],y.shape._mdf){for(L=y.localShapeCollection,L.releaseShapes(),this.m===2&&M>1?(o=this.calculateShapeEdges(e,n,y.totalShapeLength,a,F),a+=y.totalShapeLength):o=[[f,l]],T=o.length,m=0;m<T;m+=1){f=o[m][0],l=o[m][1],B.length=0,l<=1?B.push({s:y.totalShapeLength*f,e:y.totalShapeLength*l}):f>=1?B.push({s:y.totalShapeLength*(f-1),e:y.totalShapeLength*(l-1)}):(B.push({s:y.totalShapeLength*f,e:y.totalShapeLength}),B.push({s:0,e:y.totalShapeLength*(l-1)}));var h=this.addShapes(y,B[0]);if(B[0].s!==B[0].e){if(B.length>1)if(y.shape.paths.shapes[y.shape.paths._length-1].c){var u=h.pop();this.addPaths(h,L),h=this.addShapes(y,B[1],u)}else this.addPaths(h,L),h=this.addShapes(y,B[1]);this.addPaths(h,L)}}y.shape.paths=L}}},kt.prototype.addPaths=function(t,e){var n,i=t.length;for(n=0;n<i;n+=1)e.addShape(t[n])},kt.prototype.addSegment=function(t,e,n,i,s,r,c){s.setXYAt(e[0],e[1],"o",r),s.setXYAt(n[0],n[1],"i",r+1),c&&s.setXYAt(t[0],t[1],"v",r),s.setXYAt(i[0],i[1],"v",r+1)},kt.prototype.addSegmentFromArray=function(t,e,n,i){e.setXYAt(t[1],t[5],"o",n),e.setXYAt(t[2],t[6],"i",n+1),i&&e.setXYAt(t[0],t[4],"v",n),e.setXYAt(t[3],t[7],"v",n+1)},kt.prototype.addShapes=function(t,e,n){var i=t.pathsData,s=t.shape.paths.shapes,r,c=t.shape.paths._length,M,m,T=0,g,R,b,F,B=[],y,L=!0;for(n?(R=n._length,y=n._length):(n=te.newElement(),R=0,y=0),B.push(n),r=0;r<c;r+=1){for(b=i[r].lengths,n.c=s[r].c,m=s[r].c?b.length:b.length+1,M=1;M<m;M+=1)if(g=b[M-1],T+g.addedLength<e.s)T+=g.addedLength,n.c=!1;else if(T>e.e){n.c=!1;break}else e.s<=T&&e.e>=T+g.addedLength?(this.addSegment(s[r].v[M-1],s[r].o[M-1],s[r].i[M],s[r].v[M],n,R,L),L=!1):(F=E.getNewSegment(s[r].v[M-1],s[r].v[M],s[r].o[M-1],s[r].i[M],(e.s-T)/g.addedLength,(e.e-T)/g.addedLength,b[M-1]),this.addSegmentFromArray(F,n,R,L),L=!1,n.c=!1),T+=g.addedLength,R+=1;if(s[r].c&&b.length){if(g=b[M-1],T<=e.e){var f=b[M-1].addedLength;e.s<=T&&e.e>=T+f?(this.addSegment(s[r].v[M-1],s[r].o[M-1],s[r].i[0],s[r].v[0],n,R,L),L=!1):(F=E.getNewSegment(s[r].v[M-1],s[r].v[0],s[r].o[M-1],s[r].i[0],(e.s-T)/f,(e.e-T)/f,b[M-1]),this.addSegmentFromArray(F,n,R,L),L=!1,n.c=!1)}else n.c=!1;T+=g.addedLength,R+=1}if(n._length&&(n.setXYAt(n.v[y][0],n.v[y][1],"i",y),n.setXYAt(n.v[n._length-1][0],n.v[n._length-1][1],"o",n._length-1)),T>e.e)break;r<c-1&&(n=te.newElement(),L=!0,B.push(n),R=0)}return B},ut.registerModifier("tm",kt);function mt(){}P([gt],mt),mt.prototype.initModifierProperties=function(t,e){this.getValue=this.processKeys,this.rd=q.getProp(t,e.r,0,null,this),this._isAnimated=!!this.rd.effectsSequence.length},mt.prototype.processPath=function(t,e){var n=te.newElement();n.c=t.c;var i,s=t._length,r,c,M,m,T,g,R=0,b,F,B,y,L,f;for(i=0;i<s;i+=1)r=t.v[i],M=t.o[i],c=t.i[i],r[0]===M[0]&&r[1]===M[1]&&r[0]===c[0]&&r[1]===c[1]?(i===0||i===s-1)&&!t.c?(n.setTripleAt(r[0],r[1],M[0],M[1],c[0],c[1],R),R+=1):(i===0?m=t.v[s-1]:m=t.v[i-1],T=Math.sqrt(Math.pow(r[0]-m[0],2)+Math.pow(r[1]-m[1],2)),g=T?Math.min(T/2,e)/T:0,L=r[0]+(m[0]-r[0])*g,b=L,f=r[1]-(r[1]-m[1])*g,F=f,B=b-(b-r[0])*Jt,y=F-(F-r[1])*Jt,n.setTripleAt(b,F,B,y,L,f,R),R+=1,i===s-1?m=t.v[0]:m=t.v[i+1],T=Math.sqrt(Math.pow(r[0]-m[0],2)+Math.pow(r[1]-m[1],2)),g=T?Math.min(T/2,e)/T:0,B=r[0]+(m[0]-r[0])*g,b=B,y=r[1]+(m[1]-r[1])*g,F=y,L=b-(b-r[0])*Jt,f=F-(F-r[1])*Jt,n.setTripleAt(b,F,B,y,L,f,R),R+=1):(n.setTripleAt(t.v[i][0],t.v[i][1],t.o[i][0],t.o[i][1],t.i[i][0],t.i[i][1],R),R+=1);return n},mt.prototype.processShapes=function(t){var e,n,i=this.shapes.length,s,r,c=this.rd.v;if(c!==0){var M,m;for(n=0;n<i;n+=1){if(M=this.shapes[n],m=M.localShapeCollection,!(!M.shape._mdf&&!this._mdf&&!t))for(m.releaseShapes(),M.shape._mdf=!0,e=M.shape.paths.shapes,r=M.shape.paths._length,s=0;s<r;s+=1)m.addShape(this.processPath(e[s],c));M.shape.paths=M.localShapeCollection}}this.dynamicProperties.length||(this._mdf=!1)},ut.registerModifier("rd",mt);function wt(){}P([gt],wt),wt.prototype.initModifierProperties=function(t,e){this.getValue=this.processKeys,this.amount=q.getProp(t,e.a,0,null,this),this._isAnimated=!!this.amount.effectsSequence.length},wt.prototype.processPath=function(t,e){var n=e/100,i=[0,0],s=t._length,r=0;for(r=0;r<s;r+=1)i[0]+=t.v[r][0],i[1]+=t.v[r][1];i[0]/=s,i[1]/=s;var c=te.newElement();c.c=t.c;var M,m,T,g,R,b;for(r=0;r<s;r+=1)M=t.v[r][0]+(i[0]-t.v[r][0])*n,m=t.v[r][1]+(i[1]-t.v[r][1])*n,T=t.o[r][0]+(i[0]-t.o[r][0])*-n,g=t.o[r][1]+(i[1]-t.o[r][1])*-n,R=t.i[r][0]+(i[0]-t.i[r][0])*-n,b=t.i[r][1]+(i[1]-t.i[r][1])*-n,c.setTripleAt(M,m,T,g,R,b,r);return c},wt.prototype.processShapes=function(t){var e,n,i=this.shapes.length,s,r,c=this.amount.v;if(c!==0){var M,m;for(n=0;n<i;n+=1){if(M=this.shapes[n],m=M.localShapeCollection,!(!M.shape._mdf&&!this._mdf&&!t))for(m.releaseShapes(),M.shape._mdf=!0,e=M.shape.paths.shapes,r=M.shape.paths._length,s=0;s<r;s+=1)m.addShape(this.processPath(e[s],c));M.shape.paths=M.localShapeCollection}}this.dynamicProperties.length||(this._mdf=!1)},ut.registerModifier("pb",wt);function ft(){}P([gt],ft),ft.prototype.initModifierProperties=function(t,e){this.getValue=this.processKeys,this.c=q.getProp(t,e.c,0,null,this),this.o=q.getProp(t,e.o,0,null,this),this.tr=ht.getTransformProperty(t,e.tr,this),this.so=q.getProp(t,e.tr.so,0,.01,this),this.eo=q.getProp(t,e.tr.eo,0,.01,this),this.data=e,this.dynamicProperties.length||this.getValue(!0),this._isAnimated=!!this.dynamicProperties.length,this.pMatrix=new A,this.rMatrix=new A,this.sMatrix=new A,this.tMatrix=new A,this.matrix=new A},ft.prototype.applyTransforms=function(t,e,n,i,s,r){var c=r?-1:1,M=i.s.v[0]+(1-i.s.v[0])*(1-s),m=i.s.v[1]+(1-i.s.v[1])*(1-s);t.translate(i.p.v[0]*c*s,i.p.v[1]*c*s,i.p.v[2]),e.translate(-i.a.v[0],-i.a.v[1],i.a.v[2]),e.rotate(-i.r.v*c*s),e.translate(i.a.v[0],i.a.v[1],i.a.v[2]),n.translate(-i.a.v[0],-i.a.v[1],i.a.v[2]),n.scale(r?1/M:M,r?1/m:m),n.translate(i.a.v[0],i.a.v[1],i.a.v[2])},ft.prototype.init=function(t,e,n,i){for(this.elem=t,this.arr=e,this.pos=n,this.elemsData=i,this._currentCopies=0,this._elements=[],this._groups=[],this.frameId=-1,this.initDynamicPropertyContainer(t),this.initModifierProperties(t,e[n]);n>0;)n-=1,this._elements.unshift(e[n]);this.dynamicProperties.length?this.k=!0:this.getValue(!0)},ft.prototype.resetElements=function(t){var e,n=t.length;for(e=0;e<n;e+=1)t[e]._processed=!1,t[e].ty==="gr"&&this.resetElements(t[e].it)},ft.prototype.cloneElements=function(t){var e=JSON.parse(JSON.stringify(t));return this.resetElements(e),e},ft.prototype.changeGroupRender=function(t,e){var n,i=t.length;for(n=0;n<i;n+=1)t[n]._render=e,t[n].ty==="gr"&&this.changeGroupRender(t[n].it,e)},ft.prototype.processShapes=function(t){var e,n,i,s,r,c=!1;if(this._mdf||t){var M=Math.ceil(this.c.v);if(this._groups.length<M){for(;this._groups.length<M;){var m={it:this.cloneElements(this._elements),ty:"gr"};m.it.push({a:{a:0,ix:1,k:[0,0]},nm:"Transform",o:{a:0,ix:7,k:100},p:{a:0,ix:2,k:[0,0]},r:{a:1,ix:6,k:[{s:0,e:0,t:0},{s:0,e:0,t:1}]},s:{a:0,ix:3,k:[100,100]},sa:{a:0,ix:5,k:0},sk:{a:0,ix:4,k:0},ty:"tr"}),this.arr.splice(0,0,m),this._groups.splice(0,0,m),this._currentCopies+=1}this.elem.reloadShapes(),c=!0}r=0;var T;for(i=0;i<=this._groups.length-1;i+=1){if(T=r<M,this._groups[i]._render=T,this.changeGroupRender(this._groups[i].it,T),!T){var g=this.elemsData[i].it,R=g[g.length-1];R.transform.op.v!==0?(R.transform.op._mdf=!0,R.transform.op.v=0):R.transform.op._mdf=!1}r+=1}this._currentCopies=M;var b=this.o.v,F=b%1,B=b>0?Math.floor(b):Math.ceil(b),y=this.pMatrix.props,L=this.rMatrix.props,f=this.sMatrix.props;this.pMatrix.reset(),this.rMatrix.reset(),this.sMatrix.reset(),this.tMatrix.reset(),this.matrix.reset();var l=0;if(b>0){for(;l<B;)this.applyTransforms(this.pMatrix,this.rMatrix,this.sMatrix,this.tr,1,!1),l+=1;F&&(this.applyTransforms(this.pMatrix,this.rMatrix,this.sMatrix,this.tr,F,!1),l+=F)}else if(b<0){for(;l>B;)this.applyTransforms(this.pMatrix,this.rMatrix,this.sMatrix,this.tr,1,!0),l-=1;F&&(this.applyTransforms(this.pMatrix,this.rMatrix,this.sMatrix,this.tr,-F,!0),l-=F)}i=this.data.m===1?0:this._currentCopies-1,s=this.data.m===1?1:-1,r=this._currentCopies;for(var a,o;r;){if(e=this.elemsData[i].it,n=e[e.length-1].transform.mProps.v.props,o=n.length,e[e.length-1].transform.mProps._mdf=!0,e[e.length-1].transform.op._mdf=!0,e[e.length-1].transform.op.v=this._currentCopies===1?this.so.v:this.so.v+(this.eo.v-this.so.v)*(i/(this._currentCopies-1)),l!==0){for((i!==0&&s===1||i!==this._currentCopies-1&&s===-1)&&this.applyTransforms(this.pMatrix,this.rMatrix,this.sMatrix,this.tr,1,!1),this.matrix.transform(L[0],L[1],L[2],L[3],L[4],L[5],L[6],L[7],L[8],L[9],L[10],L[11],L[12],L[13],L[14],L[15]),this.matrix.transform(f[0],f[1],f[2],f[3],f[4],f[5],f[6],f[7],f[8],f[9],f[10],f[11],f[12],f[13],f[14],f[15]),this.matrix.transform(y[0],y[1],y[2],y[3],y[4],y[5],y[6],y[7],y[8],y[9],y[10],y[11],y[12],y[13],y[14],y[15]),a=0;a<o;a+=1)n[a]=this.matrix.props[a];this.matrix.reset()}else for(this.matrix.reset(),a=0;a<o;a+=1)n[a]=this.matrix.props[a];l+=1,r-=1,i+=s}}else for(r=this._currentCopies,i=0,s=1;r;)e=this.elemsData[i].it,n=e[e.length-1].transform.mProps.v.props,e[e.length-1].transform.mProps._mdf=!1,e[e.length-1].transform.op._mdf=!1,r-=1,i+=s;return c},ft.prototype.addShape=function(){},ut.registerModifier("rp",ft);function xt(){this._length=0,this._maxLength=4,this.shapes=rt(this._maxLength)}xt.prototype.addShape=function(t){this._length===this._maxLength&&(this.shapes=this.shapes.concat(rt(this._maxLength)),this._maxLength*=2),this.shapes[this._length]=t,this._length+=1},xt.prototype.releaseShapes=function(){for(var t=0;t<this._length;t+=1)te.release(this.shapes[t]);this._length=0};function Ut(t,e,n,i){this.elem=t,this.frameId=-1,this.dataProps=rt(e.length),this.renderer=n,this.k=!1,this.dashStr="",this.dashArray=ot("float32",e.length?e.length-1:0),this.dashoffset=ot("float32",1),this.initDynamicPropertyContainer(i);var s,r=e.length||0,c;for(s=0;s<r;s+=1)c=q.getProp(t,e[s].v,0,0,this),this.k=c.k||this.k,this.dataProps[s]={n:e[s].n,p:c};this.k||this.getValue(!0),this._isAnimated=this.k}Ut.prototype.getValue=function(t){if(!(this.elem.globalData.frameId===this.frameId&&!t)&&(this.frameId=this.elem.globalData.frameId,this.iterateDynamicProperties(),this._mdf=this._mdf||t,this._mdf)){var e=0,n=this.dataProps.length;for(this.renderer==="svg"&&(this.dashStr=""),e=0;e<n;e+=1)this.dataProps[e].n!=="o"?this.renderer==="svg"?this.dashStr+=" "+this.dataProps[e].p.v:this.dashArray[e]=this.dataProps[e].p.v:this.dashoffset[0]=this.dataProps[e].p.v}},P([H],Ut);function Bt(t,e,n){this.data=e,this.c=ot("uint8c",e.p*4);var i=e.k.k[0].s?e.k.k[0].s.length-e.p*4:e.k.k.length-e.p*4;this.o=ot("float32",i),this._cmdf=!1,this._omdf=!1,this._collapsable=this.checkCollapsable(),this._hasOpacity=i,this.initDynamicPropertyContainer(n),this.prop=q.getProp(t,e.k,1,null,this),this.k=this.prop.k,this.getValue(!0)}Bt.prototype.comparePoints=function(t,e){for(var n=0,i=this.o.length/2,s;n<i;){if(s=Math.abs(t[n*4]-t[e*4+n*2]),s>.01)return!1;n+=1}return!0},Bt.prototype.checkCollapsable=function(){if(this.o.length/2!==this.c.length/4)return!1;if(this.data.k.k[0].s)for(var t=0,e=this.data.k.k.length;t<e;){if(!this.comparePoints(this.data.k.k[t].s,this.data.p))return!1;t+=1}else if(!this.comparePoints(this.data.k.k,this.data.p))return!1;return!0},Bt.prototype.getValue=function(t){if(this.prop.getValue(),this._mdf=!1,this._cmdf=!1,this._omdf=!1,this.prop._mdf||t){var e,n=this.data.p*4,i,s;for(e=0;e<n;e+=1)i=e%4===0?100:255,s=Math.round(this.prop.v[e]*i),this.c[e]!==s&&(this.c[e]=s,this._cmdf=!t);if(this.o.length)for(n=this.prop.v.length,e=this.data.p*4;e<n;e+=1)i=e%2===0?100:1,s=e%2===0?Math.round(this.prop.v[e]*100):this.prop.v[e],this.o[e-this.data.p*4]!==s&&(this.o[e-this.data.p*4]=s,this._omdf=!t);this._mdf=!t}},P([H],Bt);var Ct=function(t,e,n,i){if(e===0)return"";var s=t.o,r=t.i,c=t.v,M,m=" M"+i.applyToPointStringified(c[0][0],c[0][1]);for(M=1;M<e;M+=1)m+=" C"+i.applyToPointStringified(s[M-1][0],s[M-1][1])+" "+i.applyToPointStringified(r[M][0],r[M][1])+" "+i.applyToPointStringified(c[M][0],c[M][1]);return n&&e&&(m+=" C"+i.applyToPointStringified(s[M-1][0],s[M-1][1])+" "+i.applyToPointStringified(r[0][0],r[0][1])+" "+i.applyToPointStringified(c[0][0],c[0][1]),m+="z"),m},Dt=(function(){function t(e){this.audios=[],this.audioFactory=e,this._volume=1,this._isMuted=!1}return t.prototype={addAudio:function(e){this.audios.push(e)},pause:function(){var e,n=this.audios.length;for(e=0;e<n;e+=1)this.audios[e].pause()},resume:function(){var e,n=this.audios.length;for(e=0;e<n;e+=1)this.audios[e].resume()},setRate:function(e){var n,i=this.audios.length;for(n=0;n<i;n+=1)this.audios[n].setRate(e)},createAudio:function(e){return this.audioFactory?this.audioFactory(e):Howl?new Howl({src:[e]}):{isPlaying:!1,play:function(){this.isPlaying=!0},seek:function(){this.isPlaying=!1},playing:function(){},rate:function(){},setVolume:function(){}}},setAudioFactory:function(e){this.audioFactory=e},setVolume:function(e){this._volume=e,this._updateVolume()},mute:function(){this._isMuted=!0,this._updateVolume()},unmute:function(){this._isMuted=!1,this._updateVolume()},getVolume:function(){return this._volume},_updateVolume:function(){var e,n=this.audios.length;for(e=0;e<n;e+=1)this.audios[e].volume(this._volume*(this._isMuted?0:1))}},function(){return new t}})(),Ft=(function(){var t=(function(){var f=zt("canvas");f.width=1,f.height=1;var l=f.getContext("2d");return l.fillStyle="rgba(0,0,0,0)",l.fillRect(0,0,1,1),f})();function e(){this.loadedAssets+=1,this.loadedAssets===this.totalImages&&this.loadedFootagesCount===this.totalFootages&&this.imagesLoadedCb&&this.imagesLoadedCb(null)}function n(){this.loadedFootagesCount+=1,this.loadedAssets===this.totalImages&&this.loadedFootagesCount===this.totalFootages&&this.imagesLoadedCb&&this.imagesLoadedCb(null)}function i(f,l,a){var o="";if(f.e)o=f.p;else if(l){var h=f.p;h.indexOf("images/")!==-1&&(h=h.split("/")[1]),o=l+h}else o=a,o+=f.u?f.u:"",o+=f.p;return o}function s(f){var l=0,a=setInterval(function(){(f.getBBox().width||l>500)&&(this._imageLoaded(),clearInterval(a)),l+=1}.bind(this),50)}function r(f){var l=i(f,this.assetsPath,this.path),a=Z("image");he?this.testImageLoaded(a):a.addEventListener("load",this._imageLoaded,!1),a.addEventListener("error",function(){o.img=t,this._imageLoaded()}.bind(this),!1),a.setAttributeNS("http://www.w3.org/1999/xlink","href",l),this._elementHelper.append?this._elementHelper.append(a):this._elementHelper.appendChild(a);var o={img:a,assetData:f};return o}function c(f){var l=i(f,this.assetsPath,this.path),a=zt("img");a.crossOrigin="anonymous",a.addEventListener("load",this._imageLoaded,!1),a.addEventListener("error",function(){o.img=t,this._imageLoaded()}.bind(this),!1),a.src=l;var o={img:a,assetData:f};return o}function M(f){var l={assetData:f},a=i(f,this.assetsPath,this.path);return k.loadData(a,function(o){l.img=o,this._footageLoaded()}.bind(this),function(){l.img={},this._footageLoaded()}.bind(this)),l}function m(f,l){this.imagesLoadedCb=l;var a,o=f.length;for(a=0;a<o;a+=1)f[a].layers||(!f[a].t||f[a].t==="seq"?(this.totalImages+=1,this.images.push(this._createImageData(f[a]))):f[a].t===3&&(this.totalFootages+=1,this.images.push(this.createFootageData(f[a]))))}function T(f){this.path=f||""}function g(f){this.assetsPath=f||""}function R(f){for(var l=0,a=this.images.length;l<a;){if(this.images[l].assetData===f)return this.images[l].img;l+=1}return null}function b(){this.imagesLoadedCb=null,this.images.length=0}function F(){return this.totalImages===this.loadedAssets}function B(){return this.totalFootages===this.loadedFootagesCount}function y(f,l){f==="svg"?(this._elementHelper=l,this._createImageData=this.createImageData.bind(this)):this._createImageData=this.createImgData.bind(this)}function L(){this._imageLoaded=e.bind(this),this._footageLoaded=n.bind(this),this.testImageLoaded=s.bind(this),this.createFootageData=M.bind(this),this.assetsPath="",this.path="",this.totalImages=0,this.totalFootages=0,this.loadedAssets=0,this.loadedFootagesCount=0,this.imagesLoadedCb=null,this.images=[]}return L.prototype={loadAssets:m,setAssetsPath:g,setPath:T,loadedImages:F,loadedFootages:B,destroy:b,getAsset:R,createImgData:c,createImageData:r,imageLoaded:e,footageLoaded:n,setCacheType:y},L})(),Ht=(function(){var t={maskType:!0};return(/MSIE 10/i.test(navigator.userAgent)||/MSIE 9/i.test(navigator.userAgent)||/rv:11.0/i.test(navigator.userAgent)||/Edge\/\d./i.test(navigator.userAgent))&&(t.maskType=!1),t})(),Nt=(function(){var t={};t.createFilter=e,t.createAlphaToLuminanceFilter=n;function e(i,s){var r=Z("filter");return r.setAttribute("id",i),s!==!0&&(r.setAttribute("filterUnits","objectBoundingBox"),r.setAttribute("x","0%"),r.setAttribute("y","0%"),r.setAttribute("width","100%"),r.setAttribute("height","100%")),r}function n(){var i=Z("feColorMatrix");return i.setAttribute("type","matrix"),i.setAttribute("color-interpolation-filters","sRGB"),i.setAttribute("values","0 0 0 1 0  0 0 0 1 0  0 0 0 1 0  0 0 0 1 1"),i}return t})();function qt(t,e,n){this._isFirstFrame=!0,this._hasMaskedPath=!1,this._frameId=-1,this._textData=t,this._renderType=e,this._elem=n,this._animatorsData=rt(this._textData.a.length),this._pathData={},this._moreOptions={alignment:{}},this.renderedLetters=[],this.lettersChangedFlag=!1,this.initDynamicPropertyContainer(n)}qt.prototype.searchProperties=function(){var t,e=this._textData.a.length,n,i=q.getProp;for(t=0;t<e;t+=1)n=this._textData.a[t],this._animatorsData[t]=new re(this._elem,n,this);this._textData.p&&"m"in this._textData.p?(this._pathData={a:i(this._elem,this._textData.p.a,0,0,this),f:i(this._elem,this._textData.p.f,0,0,this),l:i(this._elem,this._textData.p.l,0,0,this),r:i(this._elem,this._textData.p.r,0,0,this),p:i(this._elem,this._textData.p.p,0,0,this),m:this._elem.maskManager.getMaskProperty(this._textData.p.m)},this._hasMaskedPath=!0):this._hasMaskedPath=!1,this._moreOptions.alignment=i(this._elem,this._textData.m.a,1,0,this)},qt.prototype.getMeasures=function(t,e){if(this.lettersChangedFlag=e,!(!this._mdf&&!this._isFirstFrame&&!e&&(!this._hasMaskedPath||!this._pathData.m._mdf))){this._isFirstFrame=!1;var n=this._moreOptions.alignment.v,i=this._animatorsData,s=this._textData,r=this.mHelper,c=this._renderType,M=this.renderedLetters.length,m,T,g,R,b=t.l,F,B,y,L,f,l,a,o,h,u,v,z,Q,at,lt;if(this._hasMaskedPath){if(lt=this._pathData.m,!this._pathData.n||this._pathData._mdf){var it=lt.v;this._pathData.r.v&&(it=it.reverse()),F={tLength:0,segments:[]},R=it._length-1;var X;for(z=0,g=0;g<R;g+=1)X=E.buildBezierData(it.v[g],it.v[g+1],[it.o[g][0]-it.v[g][0],it.o[g][1]-it.v[g][1]],[it.i[g+1][0]-it.v[g+1][0],it.i[g+1][1]-it.v[g+1][1]]),F.tLength+=X.segmentLength,F.segments.push(X),z+=X.segmentLength;g=R,lt.v.c&&(X=E.buildBezierData(it.v[g],it.v[0],[it.o[g][0]-it.v[g][0],it.o[g][1]-it.v[g][1]],[it.i[0][0]-it.v[0][0],it.i[0][1]-it.v[0][1]]),F.tLength+=X.segmentLength,F.segments.push(X),z+=X.segmentLength),this._pathData.pi=F}if(F=this._pathData.pi,B=this._pathData.f.v,a=0,l=1,L=0,f=!0,u=F.segments,B<0&&lt.v.c)for(F.tLength<Math.abs(B)&&(B=-Math.abs(B)%F.tLength),a=u.length-1,h=u[a].points,l=h.length-1;B<0;)B+=h[l].partialLength,l-=1,l<0&&(a-=1,h=u[a].points,l=h.length-1);h=u[a].points,o=h[l-1],y=h[l],v=y.partialLength}R=b.length,m=0,T=0;var W=t.finalSize*1.2*.714,K=!0,_,d,w,O,nt;O=i.length;var G,_t=-1,Mt,St,Qt,ne=B,pe=a,me=l,we=-1,le,Kt,ge,dt,jt,Ie,He,ze,Ee="",Be=this.defaultPropsArray,Ve;if(t.j===2||t.j===1){var fe=0,Ne=0,Ze=t.j===2?-.5:-1,Ce=0,je=!0;for(g=0;g<R;g+=1)if(b[g].n){for(fe&&(fe+=Ne);Ce<g;)b[Ce].animatorJustifyOffset=fe,Ce+=1;fe=0,je=!0}else{for(w=0;w<O;w+=1)_=i[w].a,_.t.propType&&(je&&t.j===2&&(Ne+=_.t.v*Ze),d=i[w].s,G=d.getMult(b[g].anIndexes[w],s.a[w].s.totalChars),G.length?fe+=_.t.v*G[0]*Ze:fe+=_.t.v*G*Ze);je=!1}for(fe&&(fe+=Ne);Ce<g;)b[Ce].animatorJustifyOffset=fe,Ce+=1}for(g=0;g<R;g+=1){if(r.reset(),le=1,b[g].n)m=0,T+=t.yOffset,T+=K?1:0,B=ne,K=!1,this._hasMaskedPath&&(a=pe,l=me,h=u[a].points,o=h[l-1],y=h[l],v=y.partialLength,L=0),Ee="",ze="",Ie="",Ve="",Be=this.defaultPropsArray;else{if(this._hasMaskedPath){if(we!==b[g].line){switch(t.j){case 1:B+=z-t.lineWidths[b[g].line];break;case 2:B+=(z-t.lineWidths[b[g].line])/2}we=b[g].line}_t!==b[g].ind&&(b[_t]&&(B+=b[_t].extra),B+=b[g].an/2,_t=b[g].ind),B+=n[0]*b[g].an*.005;var ke=0;for(w=0;w<O;w+=1)_=i[w].a,_.p.propType&&(d=i[w].s,G=d.getMult(b[g].anIndexes[w],s.a[w].s.totalChars),G.length?ke+=_.p.v[0]*G[0]:ke+=_.p.v[0]*G),_.a.propType&&(d=i[w].s,G=d.getMult(b[g].anIndexes[w],s.a[w].s.totalChars),G.length?ke+=_.a.v[0]*G[0]:ke+=_.a.v[0]*G);for(f=!0,this._pathData.a.v&&(B=b[0].an*.5+(z-this._pathData.f.v-b[0].an*.5-b[b.length-1].an*.5)*_t/(R-1),B+=this._pathData.f.v);f;)L+v>=B+ke||!h?(Q=(B+ke-L)/y.partialLength,St=o.point[0]+(y.point[0]-o.point[0])*Q,Qt=o.point[1]+(y.point[1]-o.point[1])*Q,r.translate(-n[0]*b[g].an*.005,-(n[1]*W)*.01),f=!1):h&&(L+=y.partialLength,l+=1,l>=h.length&&(l=0,a+=1,u[a]?h=u[a].points:lt.v.c?(l=0,a=0,h=u[a].points):(L-=y.partialLength,h=null)),h&&(o=y,y=h[l],v=y.partialLength));Mt=b[g].an/2-b[g].add,r.translate(-Mt,0,0)}else Mt=b[g].an/2-b[g].add,r.translate(-Mt,0,0),r.translate(-n[0]*b[g].an*.005,-n[1]*W*.01,0);for(w=0;w<O;w+=1)_=i[w].a,_.t.propType&&(d=i[w].s,G=d.getMult(b[g].anIndexes[w],s.a[w].s.totalChars),(m!==0||t.j!==0)&&(this._hasMaskedPath?G.length?B+=_.t.v*G[0]:B+=_.t.v*G:G.length?m+=_.t.v*G[0]:m+=_.t.v*G));for(t.strokeWidthAnim&&(ge=t.sw||0),t.strokeColorAnim&&(t.sc?Kt=[t.sc[0],t.sc[1],t.sc[2]]:Kt=[0,0,0]),t.fillColorAnim&&t.fc&&(dt=[t.fc[0],t.fc[1],t.fc[2]]),w=0;w<O;w+=1)_=i[w].a,_.a.propType&&(d=i[w].s,G=d.getMult(b[g].anIndexes[w],s.a[w].s.totalChars),G.length?r.translate(-_.a.v[0]*G[0],-_.a.v[1]*G[1],_.a.v[2]*G[2]):r.translate(-_.a.v[0]*G,-_.a.v[1]*G,_.a.v[2]*G));for(w=0;w<O;w+=1)_=i[w].a,_.s.propType&&(d=i[w].s,G=d.getMult(b[g].anIndexes[w],s.a[w].s.totalChars),G.length?r.scale(1+(_.s.v[0]-1)*G[0],1+(_.s.v[1]-1)*G[1],1):r.scale(1+(_.s.v[0]-1)*G,1+(_.s.v[1]-1)*G,1));for(w=0;w<O;w+=1){if(_=i[w].a,d=i[w].s,G=d.getMult(b[g].anIndexes[w],s.a[w].s.totalChars),_.sk.propType&&(G.length?r.skewFromAxis(-_.sk.v*G[0],_.sa.v*G[1]):r.skewFromAxis(-_.sk.v*G,_.sa.v*G)),_.r.propType&&(G.length?r.rotateZ(-_.r.v*G[2]):r.rotateZ(-_.r.v*G)),_.ry.propType&&(G.length?r.rotateY(_.ry.v*G[1]):r.rotateY(_.ry.v*G)),_.rx.propType&&(G.length?r.rotateX(_.rx.v*G[0]):r.rotateX(_.rx.v*G)),_.o.propType&&(G.length?le+=(_.o.v*G[0]-le)*G[0]:le+=(_.o.v*G-le)*G),t.strokeWidthAnim&&_.sw.propType&&(G.length?ge+=_.sw.v*G[0]:ge+=_.sw.v*G),t.strokeColorAnim&&_.sc.propType)for(jt=0;jt<3;jt+=1)G.length?Kt[jt]+=(_.sc.v[jt]-Kt[jt])*G[0]:Kt[jt]+=(_.sc.v[jt]-Kt[jt])*G;if(t.fillColorAnim&&t.fc){if(_.fc.propType)for(jt=0;jt<3;jt+=1)G.length?dt[jt]+=(_.fc.v[jt]-dt[jt])*G[0]:dt[jt]+=(_.fc.v[jt]-dt[jt])*G;_.fh.propType&&(G.length?dt=$(dt,_.fh.v*G[0]):dt=$(dt,_.fh.v*G)),_.fs.propType&&(G.length?dt=tt(dt,_.fs.v*G[0]):dt=tt(dt,_.fs.v*G)),_.fb.propType&&(G.length?dt=Y(dt,_.fb.v*G[0]):dt=Y(dt,_.fb.v*G))}}for(w=0;w<O;w+=1)_=i[w].a,_.p.propType&&(d=i[w].s,G=d.getMult(b[g].anIndexes[w],s.a[w].s.totalChars),this._hasMaskedPath?G.length?r.translate(0,_.p.v[1]*G[0],-_.p.v[2]*G[1]):r.translate(0,_.p.v[1]*G,-_.p.v[2]*G):G.length?r.translate(_.p.v[0]*G[0],_.p.v[1]*G[1],-_.p.v[2]*G[2]):r.translate(_.p.v[0]*G,_.p.v[1]*G,-_.p.v[2]*G));if(t.strokeWidthAnim&&(Ie=ge<0?0:ge),t.strokeColorAnim&&(He="rgb("+Math.round(Kt[0]*255)+","+Math.round(Kt[1]*255)+","+Math.round(Kt[2]*255)+")"),t.fillColorAnim&&t.fc&&(ze="rgb("+Math.round(dt[0]*255)+","+Math.round(dt[1]*255)+","+Math.round(dt[2]*255)+")"),this._hasMaskedPath){if(r.translate(0,-t.ls),r.translate(0,n[1]*W*.01+T,0),this._pathData.p.v){at=(y.point[1]-o.point[1])/(y.point[0]-o.point[0]);var Ke=Math.atan(at)*180/Math.PI;y.point[0]<o.point[0]&&(Ke+=180),r.rotate(-Ke*Math.PI/180)}r.translate(St,Qt,0),B-=n[0]*b[g].an*.005,b[g+1]&&_t!==b[g+1].ind&&(B+=b[g].an/2,B+=t.tr*.001*t.finalSize)}else{switch(r.translate(m,T,0),t.ps&&r.translate(t.ps[0],t.ps[1]+t.ascent,0),t.j){case 1:r.translate(b[g].animatorJustifyOffset+t.justifyOffset+(t.boxWidth-t.lineWidths[b[g].line]),0,0);break;case 2:r.translate(b[g].animatorJustifyOffset+t.justifyOffset+(t.boxWidth-t.lineWidths[b[g].line])/2,0,0)}r.translate(0,-t.ls),r.translate(Mt,0,0),r.translate(n[0]*b[g].an*.005,n[1]*W*.01,0),m+=b[g].l+t.tr*.001*t.finalSize}c==="html"?Ee=r.toCSS():c==="svg"?Ee=r.to2dCSS():Be=[r.props[0],r.props[1],r.props[2],r.props[3],r.props[4],r.props[5],r.props[6],r.props[7],r.props[8],r.props[9],r.props[10],r.props[11],r.props[12],r.props[13],r.props[14],r.props[15]],Ve=le}M<=g?(nt=new be(Ve,Ie,He,ze,Ee,Be),this.renderedLetters.push(nt),M+=1,this.lettersChangedFlag=!0):(nt=this.renderedLetters[g],this.lettersChangedFlag=nt.update(Ve,Ie,He,ze,Ee,Be)||this.lettersChangedFlag)}}},qt.prototype.getValue=function(){this._elem.globalData.frameId!==this._frameId&&(this._frameId=this._elem.globalData.frameId,this.iterateDynamicProperties())},qt.prototype.mHelper=new A,qt.prototype.defaultPropsArray=[],P([H],qt);function re(t,e,n){var i={propType:!1},s=q.getProp,r=e.a;this.a={r:r.r?s(t,r.r,0,Pt,n):i,rx:r.rx?s(t,r.rx,0,Pt,n):i,ry:r.ry?s(t,r.ry,0,Pt,n):i,sk:r.sk?s(t,r.sk,0,Pt,n):i,sa:r.sa?s(t,r.sa,0,Pt,n):i,s:r.s?s(t,r.s,1,.01,n):i,a:r.a?s(t,r.a,1,0,n):i,o:r.o?s(t,r.o,0,.01,n):i,p:r.p?s(t,r.p,1,0,n):i,sw:r.sw?s(t,r.sw,0,0,n):i,sc:r.sc?s(t,r.sc,1,0,n):i,fc:r.fc?s(t,r.fc,1,0,n):i,fh:r.fh?s(t,r.fh,0,0,n):i,fs:r.fs?s(t,r.fs,0,.01,n):i,fb:r.fb?s(t,r.fb,0,.01,n):i,t:r.t?s(t,r.t,0,0,n):i},this.s=Fe.getTextSelectorProp(t,e.s,n),this.s.t=e.s.t}function be(t,e,n,i,s,r){this.o=t,this.sw=e,this.sc=n,this.fc=i,this.m=s,this.p=r,this._mdf={o:!0,sw:!!e,sc:!!n,fc:!!i,m:!0,p:!0}}be.prototype.update=function(t,e,n,i,s,r){this._mdf.o=!1,this._mdf.sw=!1,this._mdf.sc=!1,this._mdf.fc=!1,this._mdf.m=!1,this._mdf.p=!1;var c=!1;return this.o!==t&&(this.o=t,this._mdf.o=!0,c=!0),this.sw!==e&&(this.sw=e,this._mdf.sw=!0,c=!0),this.sc!==n&&(this.sc=n,this._mdf.sc=!0,c=!0),this.fc!==i&&(this.fc=i,this._mdf.fc=!0,c=!0),this.m!==s&&(this.m=s,this._mdf.m=!0,c=!0),r.length&&(this.p[0]!==r[0]||this.p[1]!==r[1]||this.p[4]!==r[4]||this.p[5]!==r[5]||this.p[12]!==r[12]||this.p[13]!==r[13])&&(this.p=r,this._mdf.p=!0,c=!0),c};function ae(t,e){this._frameId=Tt,this.pv="",this.v="",this.kf=!1,this._isFirstFrame=!0,this._mdf=!1,this.data=e,this.elem=t,this.comp=this.elem.comp,this.keysIndex=0,this.canResize=!1,this.minimumFontSize=1,this.effectsSequence=[],this.currentData={ascent:0,boxWidth:this.defaultBoxWidth,f:"",fStyle:"",fWeight:"",fc:"",j:"",justifyOffset:"",l:[],lh:0,lineWidths:[],ls:"",of:"",s:"",sc:"",sw:0,t:0,tr:0,sz:0,ps:null,fillColorAnim:!1,strokeColorAnim:!1,strokeWidthAnim:!1,yOffset:0,finalSize:0,finalText:[],finalLineHeight:0,__complete:!1},this.copyData(this.currentData,this.data.d.k[0].s),this.searchProperty()||this.completeTextData(this.currentData)}ae.prototype.defaultBoxWidth=[0,0],ae.prototype.copyData=function(t,e){for(var n in e)Object.prototype.hasOwnProperty.call(e,n)&&(t[n]=e[n]);return t},ae.prototype.setCurrentData=function(t){t.__complete||this.completeTextData(t),this.currentData=t,this.currentData.boxWidth=this.currentData.boxWidth||this.defaultBoxWidth,this._mdf=!0},ae.prototype.searchProperty=function(){return this.searchKeyframes()},ae.prototype.searchKeyframes=function(){return this.kf=this.data.d.k.length>1,this.kf&&this.addEffect(this.getKeyframeValue.bind(this)),this.kf},ae.prototype.addEffect=function(t){this.effectsSequence.push(t),this.elem.addDynamicProperty(this)},ae.prototype.getValue=function(t){if(!((this.elem.globalData.frameId===this.frameId||!this.effectsSequence.length)&&!t)){this.currentData.t=this.data.d.k[this.keysIndex].s.t;var e=this.currentData,n=this.keysIndex;if(this.lock){this.setCurrentData(this.currentData);return}this.lock=!0,this._mdf=!1;var i,s=this.effectsSequence.length,r=t||this.data.d.k[this.keysIndex].s;for(i=0;i<s;i+=1)n!==this.keysIndex?r=this.effectsSequence[i](r,r.t):r=this.effectsSequence[i](this.currentData,r.t);e!==r&&this.setCurrentData(r),this.v=this.currentData,this.pv=this.v,this.lock=!1,this.frameId=this.elem.globalData.frameId}},ae.prototype.getKeyframeValue=function(){for(var t=this.data.d.k,e=this.elem.comp.renderedFrame,n=0,i=t.length;n<=i-1&&!(n===i-1||t[n+1].t>e);)n+=1;return this.keysIndex!==n&&(this.keysIndex=n),this.data.d.k[this.keysIndex].s},ae.prototype.buildFinalText=function(t){for(var e=[],n=0,i=t.length,s,r,c=!1;n<i;)s=t.charCodeAt(n),N.isCombinedCharacter(s)?e[e.length-1]+=t.charAt(n):s>=55296&&s<=56319?(r=t.charCodeAt(n+1),r>=56320&&r<=57343?(c||N.isModifier(s,r)?(e[e.length-1]+=t.substr(n,2),c=!1):e.push(t.substr(n,2)),n+=1):e.push(t.charAt(n))):s>56319?(r=t.charCodeAt(n+1),N.isZeroWidthJoiner(s,r)?(c=!0,e[e.length-1]+=t.substr(n,2),n+=1):e.push(t.charAt(n))):N.isZeroWidthJoiner(s)?(e[e.length-1]+=t.charAt(n),c=!0):e.push(t.charAt(n)),n+=1;return e},ae.prototype.completeTextData=function(t){t.__complete=!0;var e=this.elem.globalData.fontManager,n=this.data,i=[],s,r,c,M=0,m,T=n.m.g,g=0,R=0,b=0,F=[],B=0,y=0,L,f,l=e.getFontByName(t.f),a,o=0,h=V(l);t.fWeight=h.weight,t.fStyle=h.style,t.finalSize=t.s,t.finalText=this.buildFinalText(t.t),r=t.finalText.length,t.finalLineHeight=t.lh;var u=t.tr/1e3*t.finalSize,v;if(t.sz)for(var z=!0,Q=t.sz[0],at=t.sz[1],lt,it;z;){it=this.buildFinalText(t.t),lt=0,B=0,r=it.length,u=t.tr/1e3*t.finalSize;var X=-1;for(s=0;s<r;s+=1)v=it[s].charCodeAt(0),c=!1,it[s]===" "?X=s:(v===13||v===3)&&(B=0,c=!0,lt+=t.finalLineHeight||t.finalSize*1.2),e.chars?(a=e.getCharData(it[s],l.fStyle,l.fFamily),o=c?0:a.w*t.finalSize/100):o=e.measureText(it[s],t.f,t.finalSize),B+o>Q&&it[s]!==" "?(X===-1?r+=1:s=X,lt+=t.finalLineHeight||t.finalSize*1.2,it.splice(s,X===s?1:0,"\r"),X=-1,B=0):(B+=o,B+=u);lt+=l.ascent*t.finalSize/100,this.canResize&&t.finalSize>this.minimumFontSize&&at<lt?(t.finalSize-=1,t.finalLineHeight=t.finalSize*t.lh/t.s):(t.finalText=it,r=t.finalText.length,z=!1)}B=-u,o=0;var W=0,K;for(s=0;s<r;s+=1)if(c=!1,K=t.finalText[s],v=K.charCodeAt(0),v===13||v===3?(W=0,F.push(B),y=B>y?B:y,B=-2*u,m="",c=!0,b+=1):m=K,e.chars?(a=e.getCharData(K,l.fStyle,e.getFontByName(t.f).fFamily),o=c?0:a.w*t.finalSize/100):o=e.measureText(m,t.f,t.finalSize),K===" "?W+=o+u:(B+=o+u+W,W=0),i.push({l:o,an:o,add:g,n:c,anIndexes:[],val:m,line:b,animatorJustifyOffset:0}),T==2){if(g+=o,m===""||m===" "||s===r-1){for((m===""||m===" ")&&(g-=o);R<=s;)i[R].an=g,i[R].ind=M,i[R].extra=o,R+=1;M+=1,g=0}}else if(T==3){if(g+=o,m===""||s===r-1){for(m===""&&(g-=o);R<=s;)i[R].an=g,i[R].ind=M,i[R].extra=o,R+=1;g=0,M+=1}}else i[M].ind=M,i[M].extra=0,M+=1;if(t.l=i,y=B>y?B:y,F.push(B),t.sz)t.boxWidth=t.sz[0],t.justifyOffset=0;else switch(t.boxWidth=y,t.j){case 1:t.justifyOffset=-t.boxWidth;break;case 2:t.justifyOffset=-t.boxWidth/2;break;default:t.justifyOffset=0}t.lineWidths=F;var _=n.a,d,w;f=_.length;var O,nt,G=[];for(L=0;L<f;L+=1){for(d=_[L],d.a.sc&&(t.strokeColorAnim=!0),d.a.sw&&(t.strokeWidthAnim=!0),(d.a.fc||d.a.fh||d.a.fs||d.a.fb)&&(t.fillColorAnim=!0),nt=0,O=d.s.b,s=0;s<r;s+=1)w=i[s],w.anIndexes[L]=nt,(O==1&&w.val!==""||O==2&&w.val!==""&&w.val!==" "||O==3&&(w.n||w.val==" "||s==r-1)||O==4&&(w.n||s==r-1))&&(d.s.rn===1&&G.push(nt),nt+=1);n.a[L].s.totalChars=nt;var _t=-1,Mt;if(d.s.rn===1)for(s=0;s<r;s+=1)w=i[s],_t!=w.anIndexes[L]&&(_t=w.anIndexes[L],Mt=G.splice(Math.floor(Math.random()*G.length),1)[0]),w.anIndexes[L]=Mt}t.yOffset=t.finalLineHeight||t.finalSize*1.2,t.ls=t.ls||0,t.ascent=l.ascent*t.finalSize/100},ae.prototype.updateDocumentData=function(t,e){e=e===void 0?this.keysIndex:e;var n=this.copyData({},this.data.d.k[e].s);n=this.copyData(n,t),this.data.d.k[e].s=n,this.recalculate(e),this.elem.addDynamicProperty(this)},ae.prototype.recalculate=function(t){var e=this.data.d.k[t].s;e.__complete=!1,this.keysIndex=0,this._isFirstFrame=!0,this.getValue(e)},ae.prototype.canResizeFont=function(t){this.canResize=t,this.recalculate(this.keysIndex),this.elem.addDynamicProperty(this)},ae.prototype.setMinimumFontSize=function(t){this.minimumFontSize=Math.floor(t)||1,this.recalculate(this.keysIndex),this.elem.addDynamicProperty(this)};var Fe=(function(){var t=Math.max,e=Math.min,n=Math.floor;function i(r,c){this._currentTextLength=-1,this.k=!1,this.data=c,this.elem=r,this.comp=r.comp,this.finalS=0,this.finalE=0,this.initDynamicPropertyContainer(r),this.s=q.getProp(r,c.s||{k:0},0,0,this),"e"in c?this.e=q.getProp(r,c.e,0,0,this):this.e={v:100},this.o=q.getProp(r,c.o||{k:0},0,0,this),this.xe=q.getProp(r,c.xe||{k:0},0,0,this),this.ne=q.getProp(r,c.ne||{k:0},0,0,this),this.sm=q.getProp(r,c.sm||{k:100},0,0,this),this.a=q.getProp(r,c.a,0,.01,this),this.dynamicProperties.length||this.getValue()}i.prototype={getMult:function(r){this._currentTextLength!==this.elem.textProperty.currentData.l.length&&this.getValue();var c=0,M=0,m=1,T=1;this.ne.v>0?c=this.ne.v/100:M=-this.ne.v/100,this.xe.v>0?m=1-this.xe.v/100:T=1+this.xe.v/100;var g=I.getBezierEasing(c,M,m,T).get,R=0,b=this.finalS,F=this.finalE,B=this.data.sh;if(B===2)F===b?R=r>=F?1:0:R=t(0,e(.5/(F-b)+(r-b)/(F-b),1)),R=g(R);else if(B===3)F===b?R=r>=F?0:1:R=1-t(0,e(.5/(F-b)+(r-b)/(F-b),1)),R=g(R);else if(B===4)F===b?R=0:(R=t(0,e(.5/(F-b)+(r-b)/(F-b),1)),R<.5?R*=2:R=1-2*(R-.5)),R=g(R);else if(B===5){if(F===b)R=0;else{var y=F-b;r=e(t(0,r+.5-b),F-b);var L=-y/2+r,f=y/2;R=Math.sqrt(1-L*L/(f*f))}R=g(R)}else B===6?(F===b?R=0:(r=e(t(0,r+.5-b),F-b),R=(1+Math.cos(Math.PI+Math.PI*2*r/(F-b)))/2),R=g(R)):(r>=n(b)&&(r-b<0?R=t(0,e(e(F,1)-(b-r),1)):R=t(0,e(F-r,1))),R=g(R));if(this.sm.v!==100){var l=this.sm.v*.01;l===0&&(l=1e-8);var a=.5-l*.5;R<a?R=0:(R=(R-a)/l,R>1&&(R=1))}return R*this.a.v},getValue:function(r){this.iterateDynamicProperties(),this._mdf=r||this._mdf,this._currentTextLength=this.elem.textProperty.currentData.l.length||0,r&&this.data.r===2&&(this.e.v=this._currentTextLength);var c=this.data.r===2?1:100/this.data.totalChars,M=this.o.v/c,m=this.s.v/c+M,T=this.e.v/c+M;if(m>T){var g=m;m=T,T=g}this.finalS=m,this.finalE=T}},P([H],i);function s(r,c,M){return new i(r,c,M)}return{getTextSelectorProp:s}})(),qe=(function(){return function(t,e,n){var i=0,s=t,r=rt(s);function c(){var m;return i?(i-=1,m=r[i]):m=e(),m}function M(m){i===s&&(r=dn.double(r),s*=2),n&&n(m),r[i]=m,i+=1}return{newElement:c,release:M}}})(),dn=(function(){function t(e){return e.concat(rt(e.length))}return{double:t}})(),se=(function(){function t(){return ot("float32",2)}return qe(8,t)})(),te=(function(){function t(){return new U}function e(s){for(var r=s._length,c=0;c<r;c+=1)se.release(s.v[c]),se.release(s.i[c]),se.release(s.o[c]),s.v[c]=null,s.i[c]=null,s.o[c]=null;s._length=0,s.c=!1}function n(s){var r=i.newElement(),c,M=s._length===void 0?s.v.length:s._length;for(r.setLength(M),r.c=s.c,c=0;c<M;c+=1)r.setTripleAt(s.v[c][0],s.v[c][1],s.o[c][0],s.o[c][1],s.i[c][0],s.i[c][1],c);return r}var i=qe(4,t,e);return i.clone=n,i})(),de=(function(){var t={newShapeCollection:s,release:r},e=0,n=4,i=rt(n);function s(){var c;return e?(e-=1,c=i[e]):c=new xt,c}function r(c){var M,m=c._length;for(M=0;M<m;M+=1)te.release(c.shapes[M]);c._length=0,e===n&&(i=dn.double(i),n*=2),i[e]=c,e+=1}return t})(),Le=(function(){function t(){return{lengths:[],totalLength:0}}function e(n){var i,s=n.lengths.length;for(i=0;i<s;i+=1)tn.release(n.lengths[i]);n.lengths.length=0}return qe(8,t,e)})(),tn=(function(){function t(){return{addedLength:0,percents:ot("float32",Ot),lengths:ot("float32",Ot)}}return qe(8,t)})(),an=(function(){function t(e){for(var n=e.split(`\r
`),i={},s,r=0,c=0;c<n.length;c+=1)s=n[c].split(":"),s.length===2&&(i[s[0]]=s[1].trim(),r+=1);if(r===0)throw new Error;return i}return function(e){for(var n=[],i=0;i<e.length;i+=1){var s=e[i],r={time:s.tm,duration:s.dr};try{r.payload=JSON.parse(e[i].cm)}catch{try{r.payload=t(e[i].cm)}catch{r.payload={name:e[i]}}}n.push(r)}return n}})();function Gt(){}Gt.prototype.checkLayers=function(t){var e,n=this.layers.length,i;for(this.completeLayers=!0,e=n-1;e>=0;e-=1)this.elements[e]||(i=this.layers[e],i.ip-i.st<=t-this.layers[e].st&&i.op-i.st>t-this.layers[e].st&&this.buildItem(e)),this.completeLayers=this.elements[e]?this.completeLayers:!1;this.checkPendingElements()},Gt.prototype.createItem=function(t){switch(t.ty){case 2:return this.createImage(t);case 0:return this.createComp(t);case 1:return this.createSolid(t);case 3:return this.createNull(t);case 4:return this.createShape(t);case 5:return this.createText(t);case 6:return this.createAudio(t);case 13:return this.createCamera(t);case 15:return this.createFootage(t);default:return this.createNull(t)}},Gt.prototype.createCamera=function(){throw new Error("You're using a 3d camera. Try the html renderer.")},Gt.prototype.createAudio=function(t){return new ce(t,this.globalData,this)},Gt.prototype.createFootage=function(t){return new FootageElement(t,this.globalData,this)},Gt.prototype.buildAllItems=function(){var t,e=this.layers.length;for(t=0;t<e;t+=1)this.buildItem(t);this.checkPendingElements()},Gt.prototype.includeLayers=function(t){this.completeLayers=!1;var e,n=t.length,i,s=this.layers.length;for(e=0;e<n;e+=1)for(i=0;i<s;){if(this.layers[i].id===t[e].id){this.layers[i]=t[e];break}i+=1}},Gt.prototype.setProjectInterface=function(t){this.globalData.projectInterface=t},Gt.prototype.initItems=function(){this.globalData.progressiveLoad||this.buildAllItems()},Gt.prototype.buildElementParenting=function(t,e,n){for(var i=this.elements,s=this.layers,r=0,c=s.length;r<c;)s[r].ind==e&&(!i[r]||i[r]===!0?(this.buildItem(r),this.addPendingElement(t)):(n.push(i[r]),i[r].setAsParent(),s[r].parent!==void 0?this.buildElementParenting(t,s[r].parent,n):t.setHierarchy(n))),r+=1},Gt.prototype.addPendingElement=function(t){this.pendingElements.push(t)},Gt.prototype.searchExtraCompositions=function(t){var e,n=t.length;for(e=0;e<n;e+=1)if(t[e].xt){var i=this.createComp(t[e]);i.initExpressions(),this.globalData.projectInterface.registerComposition(i)}},Gt.prototype.setupGlobalData=function(t,e){this.globalData.fontManager=new N,this.globalData.fontManager.addChars(t.chars),this.globalData.fontManager.addFonts(t.fonts,e),this.globalData.getAssetData=this.animationItem.getAssetData.bind(this.animationItem),this.globalData.getAssetsPath=this.animationItem.getAssetsPath.bind(this.animationItem),this.globalData.imageLoader=this.animationItem.imagePreloader,this.globalData.audioController=this.animationItem.audioController,this.globalData.frameId=0,this.globalData.frameRate=t.fr,this.globalData.nm=t.nm,this.globalData.compSize={w:t.w,h:t.h}};function ee(t,e){this.animationItem=t,this.layers=null,this.renderedFrame=-1,this.svgElement=Z("svg");var n="";if(e&&e.title){var i=Z("title"),s=$t();i.setAttribute("id",s),i.textContent=e.title,this.svgElement.appendChild(i),n+=s}if(e&&e.description){var r=Z("desc"),c=$t();r.setAttribute("id",c),r.textContent=e.description,this.svgElement.appendChild(r),n+=" "+c}n&&this.svgElement.setAttribute("aria-labelledby",n);var M=Z("defs");this.svgElement.appendChild(M);var m=Z("g");this.svgElement.appendChild(m),this.layerElement=m,this.renderConfig={preserveAspectRatio:e&&e.preserveAspectRatio||"xMidYMid meet",imagePreserveAspectRatio:e&&e.imagePreserveAspectRatio||"xMidYMid slice",contentVisibility:e&&e.contentVisibility||"visible",progressiveLoad:e&&e.progressiveLoad||!1,hideOnTransparent:!(e&&e.hideOnTransparent===!1),viewBoxOnly:e&&e.viewBoxOnly||!1,viewBoxSize:e&&e.viewBoxSize||!1,className:e&&e.className||"",id:e&&e.id||"",focusable:e&&e.focusable,filterSize:{width:e&&e.filterSize&&e.filterSize.width||"100%",height:e&&e.filterSize&&e.filterSize.height||"100%",x:e&&e.filterSize&&e.filterSize.x||"0%",y:e&&e.filterSize&&e.filterSize.y||"0%"}},this.globalData={_mdf:!1,frameNum:-1,defs:M,renderConfig:this.renderConfig},this.elements=[],this.pendingElements=[],this.destroyed=!1,this.rendererType="svg"}P([Gt],ee),ee.prototype.createNull=function(t){return new De(t,this.globalData,this)},ee.prototype.createShape=function(t){return new Xt(t,this.globalData,this)},ee.prototype.createText=function(t){return new Qe(t,this.globalData,this)},ee.prototype.createImage=function(t){return new ln(t,this.globalData,this)},ee.prototype.createComp=function(t){return new On(t,this.globalData,this)},ee.prototype.createSolid=function(t){return new xn(t,this.globalData,this)},ee.prototype.configAnimation=function(t){this.svgElement.setAttribute("xmlns","http://www.w3.org/2000/svg"),this.renderConfig.viewBoxSize?this.svgElement.setAttribute("viewBox",this.renderConfig.viewBoxSize):this.svgElement.setAttribute("viewBox","0 0 "+t.w+" "+t.h),this.renderConfig.viewBoxOnly||(this.svgElement.setAttribute("width",t.w),this.svgElement.setAttribute("height",t.h),this.svgElement.style.width="100%",this.svgElement.style.height="100%",this.svgElement.style.transform="translate3d(0,0,0)",this.svgElement.style.contentVisibility=this.renderConfig.contentVisibility),this.renderConfig.className&&this.svgElement.setAttribute("class",this.renderConfig.className),this.renderConfig.id&&this.svgElement.setAttribute("id",this.renderConfig.id),this.renderConfig.focusable!==void 0&&this.svgElement.setAttribute("focusable",this.renderConfig.focusable),this.svgElement.setAttribute("preserveAspectRatio",this.renderConfig.preserveAspectRatio),this.animationItem.wrapper.appendChild(this.svgElement);var e=this.globalData.defs;this.setupGlobalData(t,e),this.globalData.progressiveLoad=this.renderConfig.progressiveLoad,this.data=t;var n=Z("clipPath"),i=Z("rect");i.setAttribute("width",t.w),i.setAttribute("height",t.h),i.setAttribute("x",0),i.setAttribute("y",0);var s=$t();n.setAttribute("id",s),n.appendChild(i),this.layerElement.setAttribute("clip-path","url("+At+"#"+s+")"),e.appendChild(n),this.layers=t.layers,this.elements=rt(t.layers.length)},ee.prototype.destroy=function(){this.animationItem.wrapper&&(this.animationItem.wrapper.innerText=""),this.layerElement=null,this.globalData.defs=null;var t,e=this.layers?this.layers.length:0;for(t=0;t<e;t+=1)this.elements[t]&&this.elements[t].destroy();this.elements.length=0,this.destroyed=!0,this.animationItem=null},ee.prototype.updateContainerSize=function(){},ee.prototype.buildItem=function(t){var e=this.elements;if(!(e[t]||this.layers[t].ty===99)){e[t]=!0;var n=this.createItem(this.layers[t]);e[t]=n,ue&&(this.layers[t].ty===0&&this.globalData.projectInterface.registerComposition(n),n.initExpressions()),this.appendElementInPos(n,t),this.layers[t].tt&&(!this.elements[t-1]||this.elements[t-1]===!0?(this.buildItem(t-1),this.addPendingElement(n)):n.setMatte(e[t-1].layerId))}},ee.prototype.checkPendingElements=function(){for(;this.pendingElements.length;){var t=this.pendingElements.pop();if(t.checkParenting(),t.data.tt)for(var e=0,n=this.elements.length;e<n;){if(this.elements[e]===t){t.setMatte(this.elements[e-1].layerId);break}e+=1}}},ee.prototype.renderFrame=function(t){if(!(this.renderedFrame===t||this.destroyed)){t===null?t=this.renderedFrame:this.renderedFrame=t,this.globalData.frameNum=t,this.globalData.frameId+=1,this.globalData.projectInterface.currentFrame=t,this.globalData._mdf=!1;var e,n=this.layers.length;for(this.completeLayers||this.checkLayers(t),e=n-1;e>=0;e-=1)(this.completeLayers||this.elements[e])&&this.elements[e].prepareFrame(t-this.layers[e].st);if(this.globalData._mdf)for(e=0;e<n;e+=1)(this.completeLayers||this.elements[e])&&this.elements[e].renderFrame()}},ee.prototype.appendElementInPos=function(t,e){var n=t.getBaseElement();if(n){for(var i=0,s;i<e;)this.elements[i]&&this.elements[i]!==!0&&this.elements[i].getBaseElement()&&(s=this.elements[i].getBaseElement()),i+=1;s?this.layerElement.insertBefore(n,s):this.layerElement.appendChild(n)}},ee.prototype.hide=function(){this.layerElement.style.display="none"},ee.prototype.show=function(){this.layerElement.style.display="block"};function Ue(t,e,n){this.data=t,this.element=e,this.globalData=n,this.storedData=[],this.masksProperties=this.data.masksProperties||[],this.maskElement=null;var i=this.globalData.defs,s,r=this.masksProperties?this.masksProperties.length:0;this.viewData=rt(r),this.solidPath="";var c,M=this.masksProperties,m=0,T=[],g,R,b=$t(),F,B,y,L,f="clipPath",l="clip-path";for(s=0;s<r;s+=1)if((M[s].mode!=="a"&&M[s].mode!=="n"||M[s].inv||M[s].o.k!==100||M[s].o.x)&&(f="mask",l="mask"),(M[s].mode==="s"||M[s].mode==="i")&&m===0?(F=Z("rect"),F.setAttribute("fill","#ffffff"),F.setAttribute("width",this.element.comp.data.w||0),F.setAttribute("height",this.element.comp.data.h||0),T.push(F)):F=null,c=Z("path"),M[s].mode==="n")this.viewData[s]={op:q.getProp(this.element,M[s].o,0,.01,this.element),prop:pt.getShapeProp(this.element,M[s],3),elem:c,lastPath:""},i.appendChild(c);else{m+=1,c.setAttribute("fill",M[s].mode==="s"?"#000000":"#ffffff"),c.setAttribute("clip-rule","nonzero");var a;if(M[s].x.k!==0?(f="mask",l="mask",L=q.getProp(this.element,M[s].x,0,null,this.element),a=$t(),B=Z("filter"),B.setAttribute("id",a),y=Z("feMorphology"),y.setAttribute("operator","erode"),y.setAttribute("in","SourceGraphic"),y.setAttribute("radius","0"),B.appendChild(y),i.appendChild(B),c.setAttribute("stroke",M[s].mode==="s"?"#000000":"#ffffff")):(y=null,L=null),this.storedData[s]={elem:c,x:L,expan:y,lastPath:"",lastOperator:"",filterId:a,lastRadius:0},M[s].mode==="i"){R=T.length;var o=Z("g");for(g=0;g<R;g+=1)o.appendChild(T[g]);var h=Z("mask");h.setAttribute("mask-type","alpha"),h.setAttribute("id",b+"_"+m),h.appendChild(c),i.appendChild(h),o.setAttribute("mask","url("+At+"#"+b+"_"+m+")"),T.length=0,T.push(o)}else T.push(c);M[s].inv&&!this.solidPath&&(this.solidPath=this.createLayerSolidPath()),this.viewData[s]={elem:c,lastPath:"",op:q.getProp(this.element,M[s].o,0,.01,this.element),prop:pt.getShapeProp(this.element,M[s],3),invRect:F},this.viewData[s].prop.k||this.drawPath(M[s],this.viewData[s].prop.v,this.viewData[s])}for(this.maskElement=Z(f),r=T.length,s=0;s<r;s+=1)this.maskElement.appendChild(T[s]);m>0&&(this.maskElement.setAttribute("id",b),this.element.maskedElement.setAttribute(l,"url("+At+"#"+b+")"),i.appendChild(this.maskElement)),this.viewData.length&&this.element.addRenderableComponent(this)}Ue.prototype.getMaskProperty=function(t){return this.viewData[t].prop},Ue.prototype.renderFrame=function(t){var e=this.element.finalTransform.mat,n,i=this.masksProperties.length;for(n=0;n<i;n+=1)if((this.viewData[n].prop._mdf||t)&&this.drawPath(this.masksProperties[n],this.viewData[n].prop.v,this.viewData[n]),(this.viewData[n].op._mdf||t)&&this.viewData[n].elem.setAttribute("fill-opacity",this.viewData[n].op.v),this.masksProperties[n].mode!=="n"&&(this.viewData[n].invRect&&(this.element.finalTransform.mProp._mdf||t)&&this.viewData[n].invRect.setAttribute("transform",e.getInverseMatrix().to2dCSS()),this.storedData[n].x&&(this.storedData[n].x._mdf||t))){var s=this.storedData[n].expan;this.storedData[n].x.v<0?(this.storedData[n].lastOperator!=="erode"&&(this.storedData[n].lastOperator="erode",this.storedData[n].elem.setAttribute("filter","url("+At+"#"+this.storedData[n].filterId+")")),s.setAttribute("radius",-this.storedData[n].x.v)):(this.storedData[n].lastOperator!=="dilate"&&(this.storedData[n].lastOperator="dilate",this.storedData[n].elem.setAttribute("filter",null)),this.storedData[n].elem.setAttribute("stroke-width",this.storedData[n].x.v*2))}},Ue.prototype.getMaskelement=function(){return this.maskElement},Ue.prototype.createLayerSolidPath=function(){var t="M0,0 ";return t+=" h"+this.globalData.compSize.w,t+=" v"+this.globalData.compSize.h,t+=" h-"+this.globalData.compSize.w,t+=" v-"+this.globalData.compSize.h+" ",t},Ue.prototype.drawPath=function(t,e,n){var i=" M"+e.v[0][0]+","+e.v[0][1],s,r=e._length;for(s=1;s<r;s+=1)i+=" C"+e.o[s-1][0]+","+e.o[s-1][1]+" "+e.i[s][0]+","+e.i[s][1]+" "+e.v[s][0]+","+e.v[s][1];if(e.c&&r>1&&(i+=" C"+e.o[s-1][0]+","+e.o[s-1][1]+" "+e.i[0][0]+","+e.i[0][1]+" "+e.v[0][0]+","+e.v[0][1]),n.lastPath!==i){var c="";n.elem&&(e.c&&(c=t.inv?this.solidPath+i:i),n.elem.setAttribute("d",c)),n.lastPath=i}},Ue.prototype.destroy=function(){this.element=null,this.globalData=null,this.maskElement=null,this.data=null,this.masksProperties=null};function en(){}en.prototype={initHierarchy:function(){this.hierarchy=[],this._isParent=!1,this.checkParenting()},setHierarchy:function(t){this.hierarchy=t},setAsParent:function(){this._isParent=!0},checkParenting:function(){this.data.parent!==void 0&&this.comp.buildElementParenting(this,this.data.parent,[])}};function Xe(){}Xe.prototype={initFrame:function(){this._isFirstFrame=!1,this.dynamicProperties=[],this._mdf=!1},prepareProperties:function(t,e){var n,i=this.dynamicProperties.length;for(n=0;n<i;n+=1)(e||this._isParent&&this.dynamicProperties[n].propType==="transform")&&(this.dynamicProperties[n].getValue(),this.dynamicProperties[n]._mdf&&(this.globalData._mdf=!0,this._mdf=!0))},addDynamicProperty:function(t){this.dynamicProperties.indexOf(t)===-1&&this.dynamicProperties.push(t)}};function nn(){}nn.prototype={initTransform:function(){this.finalTransform={mProp:this.data.ks?ht.getTransformProperty(this,this.data.ks,this):{o:0},_matMdf:!1,_opMdf:!1,mat:new A},this.data.ao&&(this.finalTransform.mProp.autoOriented=!0),this.data.ty},renderTransform:function(){if(this.finalTransform._opMdf=this.finalTransform.mProp.o._mdf||this._isFirstFrame,this.finalTransform._matMdf=this.finalTransform.mProp._mdf||this._isFirstFrame,this.hierarchy){var t,e=this.finalTransform.mat,n=0,i=this.hierarchy.length;if(!this.finalTransform._matMdf)for(;n<i;){if(this.hierarchy[n].finalTransform.mProp._mdf){this.finalTransform._matMdf=!0;break}n+=1}if(this.finalTransform._matMdf)for(t=this.finalTransform.mProp.v.props,e.cloneFromProps(t),n=0;n<i;n+=1)t=this.hierarchy[n].finalTransform.mProp.v.props,e.transform(t[0],t[1],t[2],t[3],t[4],t[5],t[6],t[7],t[8],t[9],t[10],t[11],t[12],t[13],t[14],t[15])}},globalToLocal:function(t){var e=[];e.push(this.finalTransform);for(var n=!0,i=this.comp;n;)i.finalTransform?(i.data.hasMask&&e.splice(0,0,i.finalTransform),i=i.comp):n=!1;var s,r=e.length,c;for(s=0;s<r;s+=1)c=e[s].mat.applyToPointArray(0,0,0),t=[t[0]-c[0],t[1]-c[1],0];return t},mHelper:new A};function bn(){}bn.prototype={initRenderable:function(){this.isInRange=!1,this.hidden=!1,this.isTransparent=!1,this.renderableComponents=[]},addRenderableComponent:function(t){this.renderableComponents.indexOf(t)===-1&&this.renderableComponents.push(t)},removeRenderableComponent:function(t){this.renderableComponents.indexOf(t)!==-1&&this.renderableComponents.splice(this.renderableComponents.indexOf(t),1)},prepareRenderableFrame:function(t){this.checkLayerLimits(t)},checkTransparency:function(){this.finalTransform.mProp.o.v<=0?!this.isTransparent&&this.globalData.renderConfig.hideOnTransparent&&(this.isTransparent=!0,this.hide()):this.isTransparent&&(this.isTransparent=!1,this.show())},checkLayerLimits:function(t){this.data.ip-this.data.st<=t&&this.data.op-this.data.st>t?this.isInRange!==!0&&(this.globalData._mdf=!0,this._mdf=!0,this.isInRange=!0,this.show()):this.isInRange!==!1&&(this.globalData._mdf=!0,this.isInRange=!1,this.hide())},renderRenderable:function(){var t,e=this.renderableComponents.length;for(t=0;t<e;t+=1)this.renderableComponents[t].renderFrame(this._isFirstFrame)},sourceRectAtTime:function(){return{top:0,left:0,width:100,height:100}},getLayerSize:function(){return this.data.ty===5?{w:this.data.textData.width,h:this.data.textData.height}:{w:this.data.width,h:this.data.height}}};function sn(){}(function(){P([bn,j({initElement:function(t,e,n){this.initFrame(),this.initBaseData(t,e,n),this.initTransform(t,e,n),this.initHierarchy(),this.initRenderable(),this.initRendererElement(),this.createContainerElements(),this.createRenderableComponents(),this.createContent(),this.hide()},hide:function(){if(!this.hidden&&(!this.isInRange||this.isTransparent)){var t=this.baseElement||this.layerElement;t.style.display="none",this.hidden=!0}},show:function(){if(this.isInRange&&!this.isTransparent){if(!this.data.hd){var t=this.baseElement||this.layerElement;t.style.display="block"}this.hidden=!1,this._isFirstFrame=!0}},renderFrame:function(){this.data.hd||this.hidden||(this.renderTransform(),this.renderRenderable(),this.renderElement(),this.renderInnerContent(),this._isFirstFrame&&(this._isFirstFrame=!1))},renderInnerContent:function(){},prepareFrame:function(t){this._mdf=!1,this.prepareRenderableFrame(t),this.prepareProperties(t,this.isInRange),this.checkTransparency()},destroy:function(){this.innerElem=null,this.destroyBaseElement()}})],sn)})();function mi(t,e){this.elem=t,this.pos=e}function Tn(t,e){this.data=t,this.type=t.ty,this.d="",this.lvl=e,this._mdf=!1,this.closed=t.hd===!0,this.pElem=Z("path"),this.msElem=null}Tn.prototype.reset=function(){this.d="",this._mdf=!1};function In(t,e,n){this.caches=[],this.styles=[],this.transformers=t,this.lStr="",this.sh=n,this.lvl=e,this._isAnimated=!!n.k;for(var i=0,s=t.length;i<s;){if(t[i].mProps.dynamicProperties.length){this._isAnimated=!0;break}i+=1}}In.prototype.setAsAnimated=function(){this._isAnimated=!0};function gi(t,e,n){this.transform={mProps:t,op:e,container:n},this.elements=[],this._isAnimated=this.transform.mProps.dynamicProperties.length||this.transform.op.effectsSequence.length}function zn(t,e,n){this.initDynamicPropertyContainer(t),this.getValue=this.iterateDynamicProperties,this.o=q.getProp(t,e.o,0,.01,this),this.w=q.getProp(t,e.w,0,null,this),this.d=new Ut(t,e.d||{},"svg",this),this.c=q.getProp(t,e.c,1,255,this),this.style=n,this._isAnimated=!!this._isAnimated}P([H],zn);function Bn(t,e,n){this.initDynamicPropertyContainer(t),this.getValue=this.iterateDynamicProperties,this.o=q.getProp(t,e.o,0,.01,this),this.c=q.getProp(t,e.c,1,255,this),this.style=n}P([H],Bn);function rn(t,e,n){this.initDynamicPropertyContainer(t),this.getValue=this.iterateDynamicProperties,this.initGradientData(t,e,n)}rn.prototype.initGradientData=function(t,e,n){this.o=q.getProp(t,e.o,0,.01,this),this.s=q.getProp(t,e.s,1,null,this),this.e=q.getProp(t,e.e,1,null,this),this.h=q.getProp(t,e.h||{k:0},0,.01,this),this.a=q.getProp(t,e.a||{k:0},0,Pt,this),this.g=new Bt(t,e.g,this),this.style=n,this.stops=[],this.setGradientData(n.pElem,e),this.setGradientOpacity(e,n),this._isAnimated=!!this._isAnimated},rn.prototype.setGradientData=function(t,e){var n=$t(),i=Z(e.t===1?"linearGradient":"radialGradient");i.setAttribute("id",n),i.setAttribute("spreadMethod","pad"),i.setAttribute("gradientUnits","userSpaceOnUse");var s=[],r,c,M=e.g.p*4;for(c=0;c<M;c+=4)r=Z("stop"),i.appendChild(r),s.push(r);t.setAttribute(e.ty==="gf"?"fill":"stroke","url("+At+"#"+n+")"),this.gf=i,this.cst=s},rn.prototype.setGradientOpacity=function(t,e){if(this.g._hasOpacity&&!this.g._collapsable){var n,i,s,r=Z("mask"),c=Z("path");r.appendChild(c);var M=$t(),m=$t();r.setAttribute("id",m);var T=Z(t.t===1?"linearGradient":"radialGradient");T.setAttribute("id",M),T.setAttribute("spreadMethod","pad"),T.setAttribute("gradientUnits","userSpaceOnUse"),s=t.g.k.k[0].s?t.g.k.k[0].s.length:t.g.k.k.length;var g=this.stops;for(i=t.g.p*4;i<s;i+=2)n=Z("stop"),n.setAttribute("stop-color","rgb(255,255,255)"),T.appendChild(n),g.push(n);c.setAttribute(t.ty==="gf"?"fill":"stroke","url("+At+"#"+M+")"),t.ty==="gs"&&(c.setAttribute("stroke-linecap",x[t.lc||2]),c.setAttribute("stroke-linejoin",C[t.lj||2]),t.lj===1&&c.setAttribute("stroke-miterlimit",t.ml)),this.of=T,this.ms=r,this.ost=g,this.maskId=m,e.msElem=c}},P([H],rn);function Vn(t,e,n){this.initDynamicPropertyContainer(t),this.getValue=this.iterateDynamicProperties,this.w=q.getProp(t,e.w,0,null,this),this.d=new Ut(t,e.d||{},"svg",this),this.initGradientData(t,e,n),this._isAnimated=!!this._isAnimated}P([rn,H],Vn);function vi(){this.it=[],this.prevViewData=[],this.gr=Z("g")}var wi=(function(){var t=new A,e=new A;function n(T){switch(T.ty){case"fl":return r;case"gf":return M;case"gs":return c;case"st":return m;case"sh":case"el":case"rc":case"sr":return s;case"tr":return i;default:return null}}function i(T,g,R){(R||g.transform.op._mdf)&&g.transform.container.setAttribute("opacity",g.transform.op.v),(R||g.transform.mProps._mdf)&&g.transform.container.setAttribute("transform",g.transform.mProps.v.to2dCSS())}function s(T,g,R){var b,F,B,y,L,f,l=g.styles.length,a=g.lvl,o,h,u,v,z;for(f=0;f<l;f+=1){if(y=g.sh._mdf||R,g.styles[f].lvl<a){for(h=e.reset(),v=a-g.styles[f].lvl,z=g.transformers.length-1;!y&&v>0;)y=g.transformers[z].mProps._mdf||y,v-=1,z-=1;if(y)for(v=a-g.styles[f].lvl,z=g.transformers.length-1;v>0;)u=g.transformers[z].mProps.v.props,h.transform(u[0],u[1],u[2],u[3],u[4],u[5],u[6],u[7],u[8],u[9],u[10],u[11],u[12],u[13],u[14],u[15]),v-=1,z-=1}else h=t;if(o=g.sh.paths,F=o._length,y){for(B="",b=0;b<F;b+=1)L=o.shapes[b],L&&L._length&&(B+=Ct(L,L._length,L.c,h));g.caches[f]=B}else B=g.caches[f];g.styles[f].d+=T.hd===!0?"":B,g.styles[f]._mdf=y||g.styles[f]._mdf}}function r(T,g,R){var b=g.style;(g.c._mdf||R)&&b.pElem.setAttribute("fill","rgb("+Zt(g.c.v[0])+","+Zt(g.c.v[1])+","+Zt(g.c.v[2])+")"),(g.o._mdf||R)&&b.pElem.setAttribute("fill-opacity",g.o.v)}function c(T,g,R){M(T,g,R),m(T,g,R)}function M(T,g,R){var b=g.gf,F=g.g._hasOpacity,B=g.s.v,y=g.e.v;if(g.o._mdf||R){var L=T.ty==="gf"?"fill-opacity":"stroke-opacity";g.style.pElem.setAttribute(L,g.o.v)}if(g.s._mdf||R){var f=T.t===1?"x1":"cx",l=f==="x1"?"y1":"cy";b.setAttribute(f,B[0]),b.setAttribute(l,B[1]),F&&!g.g._collapsable&&(g.of.setAttribute(f,B[0]),g.of.setAttribute(l,B[1]))}var a,o,h,u;if(g.g._cmdf||R){a=g.cst;var v=g.g.c;for(h=a.length,o=0;o<h;o+=1)u=a[o],u.setAttribute("offset",v[o*4]+"%"),u.setAttribute("stop-color","rgb("+v[o*4+1]+","+v[o*4+2]+","+v[o*4+3]+")")}if(F&&(g.g._omdf||R)){var z=g.g.o;for(g.g._collapsable?a=g.cst:a=g.ost,h=a.length,o=0;o<h;o+=1)u=a[o],g.g._collapsable||u.setAttribute("offset",z[o*2]+"%"),u.setAttribute("stop-opacity",z[o*2+1])}if(T.t===1)(g.e._mdf||R)&&(b.setAttribute("x2",y[0]),b.setAttribute("y2",y[1]),F&&!g.g._collapsable&&(g.of.setAttribute("x2",y[0]),g.of.setAttribute("y2",y[1])));else{var Q;if((g.s._mdf||g.e._mdf||R)&&(Q=Math.sqrt(Math.pow(B[0]-y[0],2)+Math.pow(B[1]-y[1],2)),b.setAttribute("r",Q),F&&!g.g._collapsable&&g.of.setAttribute("r",Q)),g.e._mdf||g.h._mdf||g.a._mdf||R){Q||(Q=Math.sqrt(Math.pow(B[0]-y[0],2)+Math.pow(B[1]-y[1],2)));var at=Math.atan2(y[1]-B[1],y[0]-B[0]),lt=g.h.v;lt>=1?lt=.99:lt<=-1&&(lt=-.99);var it=Q*lt,X=Math.cos(at+g.a.v)*it+B[0],W=Math.sin(at+g.a.v)*it+B[1];b.setAttribute("fx",X),b.setAttribute("fy",W),F&&!g.g._collapsable&&(g.of.setAttribute("fx",X),g.of.setAttribute("fy",W))}}}function m(T,g,R){var b=g.style,F=g.d;F&&(F._mdf||R)&&F.dashStr&&(b.pElem.setAttribute("stroke-dasharray",F.dashStr),b.pElem.setAttribute("stroke-dashoffset",F.dashoffset[0])),g.c&&(g.c._mdf||R)&&b.pElem.setAttribute("stroke","rgb("+Zt(g.c.v[0])+","+Zt(g.c.v[1])+","+Zt(g.c.v[2])+")"),(g.o._mdf||R)&&b.pElem.setAttribute("stroke-opacity",g.o.v),(g.w._mdf||R)&&(b.pElem.setAttribute("stroke-width",g.w.v),b.msElem&&b.msElem.setAttribute("stroke-width",g.w.v))}return{createRenderFunction:n}})();function yi(){this.sequences={},this.sequenceList=[],this.transform_key_count=0}yi.prototype={addTransformSequence:function(t){var e,n=t.length,i="_";for(e=0;e<n;e+=1)i+=t[e].transform.key+"_";var s=this.sequences[i];return s||(s={transforms:[].concat(t),finalTransform:new A,_mdf:!1},this.sequences[i]=s,this.sequenceList.push(s)),s},processSequence:function(t,e){for(var n=0,i=t.transforms.length,s=e;n<i&&!e;){if(t.transforms[n].transform.mProps._mdf){s=!0;break}n+=1}if(s){var r;for(t.finalTransform.reset(),n=i-1;n>=0;n-=1)r=t.transforms[n].transform.mProps.v.props,t.finalTransform.transform(r[0],r[1],r[2],r[3],r[4],r[5],r[6],r[7],r[8],r[9],r[10],r[11],r[12],r[13],r[14],r[15])}t._mdf=s},processSequences:function(t){var e,n=this.sequenceList.length;for(e=0;e<n;e+=1)this.processSequence(this.sequenceList[e],t)},getNewKey:function(){return this.transform_key_count+=1,"_"+this.transform_key_count}};function Ye(){}Ye.prototype={checkMasks:function(){if(!this.data.hasMask)return!1;for(var t=0,e=this.data.masksProperties.length;t<e;){if(this.data.masksProperties[t].mode!=="n"&&this.data.masksProperties[t].cl!==!1)return!0;t+=1}return!1},initExpressions:function(){this.layerInterface=LayerExpressionInterface(this),this.data.hasMask&&this.maskManager&&this.layerInterface.registerMaskInterface(this.maskManager);var t=EffectsExpressionInterface.createEffectsInterface(this,this.layerInterface);this.layerInterface.registerEffectsInterface(t),this.data.ty===0||this.data.xt?this.compInterface=CompExpressionInterface(this):this.data.ty===4?(this.layerInterface.shapeInterface=ShapeExpressionInterface(this.shapesData,this.itemsData,this.layerInterface),this.layerInterface.content=this.layerInterface.shapeInterface):this.data.ty===5&&(this.layerInterface.textInterface=TextExpressionInterface(this),this.layerInterface.text=this.layerInterface.textInterface)},setBlendMode:function(){var t=p(this.data.bm),e=this.baseElement||this.layerElement;e.style["mix-blend-mode"]=t},initBaseData:function(t,e,n){this.globalData=e,this.comp=n,this.data=t,this.layerId=$t(),this.data.sr||(this.data.sr=1),this.effectsManager=new Mi(this.data,this,this.dynamicProperties)},getType:function(){return this.type},sourceRectAtTime:function(){}};function De(t,e,n){this.initFrame(),this.initBaseData(t,e,n),this.initFrame(),this.initTransform(t,e,n),this.initHierarchy()}De.prototype.prepareFrame=function(t){this.prepareProperties(t,!0)},De.prototype.renderFrame=function(){},De.prototype.getBaseElement=function(){return null},De.prototype.destroy=function(){},De.prototype.sourceRectAtTime=function(){},De.prototype.hide=function(){},P([Ye,nn,en,Xe],De);function on(){}on.prototype={initRendererElement:function(){this.layerElement=Z("g")},createContainerElements:function(){this.matteElement=Z("g"),this.transformedElement=this.layerElement,this.maskedElement=this.layerElement,this._sizeChanged=!1;var t=null,e,n,i;if(this.data.td){if(this.data.td==3||this.data.td==1){var s=Z("mask");s.setAttribute("id",this.layerId),s.setAttribute("mask-type",this.data.td==3?"luminance":"alpha"),s.appendChild(this.layerElement),t=s,this.globalData.defs.appendChild(s),!Ht.maskType&&this.data.td==1&&(s.setAttribute("mask-type","luminance"),e=$t(),n=Nt.createFilter(e),this.globalData.defs.appendChild(n),n.appendChild(Nt.createAlphaToLuminanceFilter()),i=Z("g"),i.appendChild(this.layerElement),t=i,s.appendChild(i),i.setAttribute("filter","url("+At+"#"+e+")"))}else if(this.data.td==2){var r=Z("mask");r.setAttribute("id",this.layerId),r.setAttribute("mask-type","alpha");var c=Z("g");r.appendChild(c),e=$t(),n=Nt.createFilter(e);var M=Z("feComponentTransfer");M.setAttribute("in","SourceGraphic"),n.appendChild(M);var m=Z("feFuncA");m.setAttribute("type","table"),m.setAttribute("tableValues","1.0 0.0"),M.appendChild(m),this.globalData.defs.appendChild(n);var T=Z("rect");T.setAttribute("width",this.comp.data.w),T.setAttribute("height",this.comp.data.h),T.setAttribute("x","0"),T.setAttribute("y","0"),T.setAttribute("fill","#ffffff"),T.setAttribute("opacity","0"),c.setAttribute("filter","url("+At+"#"+e+")"),c.appendChild(T),c.appendChild(this.layerElement),t=c,Ht.maskType||(r.setAttribute("mask-type","luminance"),n.appendChild(Nt.createAlphaToLuminanceFilter()),i=Z("g"),c.appendChild(T),i.appendChild(this.layerElement),t=i,c.appendChild(i)),this.globalData.defs.appendChild(r)}}else this.data.tt?(this.matteElement.appendChild(this.layerElement),t=this.matteElement,this.baseElement=this.matteElement):this.baseElement=this.layerElement;if(this.data.ln&&this.layerElement.setAttribute("id",this.data.ln),this.data.cl&&this.layerElement.setAttribute("class",this.data.cl),this.data.ty===0&&!this.data.hd){var g=Z("clipPath"),R=Z("path");R.setAttribute("d","M0,0 L"+this.data.w+",0 L"+this.data.w+","+this.data.h+" L0,"+this.data.h+"z");var b=$t();if(g.setAttribute("id",b),g.appendChild(R),this.globalData.defs.appendChild(g),this.checkMasks()){var F=Z("g");F.setAttribute("clip-path","url("+At+"#"+b+")"),F.appendChild(this.layerElement),this.transformedElement=F,t?t.appendChild(this.transformedElement):this.baseElement=this.transformedElement}else this.layerElement.setAttribute("clip-path","url("+At+"#"+b+")")}this.data.bm!==0&&this.setBlendMode()},renderElement:function(){this.finalTransform._matMdf&&this.transformedElement.setAttribute("transform",this.finalTransform.mat.to2dCSS()),this.finalTransform._opMdf&&this.transformedElement.setAttribute("opacity",this.finalTransform.mProp.o.v)},destroyBaseElement:function(){this.layerElement=null,this.matteElement=null,this.maskManager.destroy()},getBaseElement:function(){return this.data.hd?null:this.baseElement},createRenderableComponents:function(){this.maskManager=new Ue(this.data,this,this.globalData),this.renderableEffectsManager=new Ai(this)},setMatte:function(t){this.matteElement&&this.matteElement.setAttribute("mask","url("+At+"#"+t+")")}};function Rn(){}Rn.prototype={addShapeToModifiers:function(t){var e,n=this.shapeModifiers.length;for(e=0;e<n;e+=1)this.shapeModifiers[e].addShape(t)},isShapeInAnimatedModifiers:function(t){for(var e=0,n=this.shapeModifiers.length;e<n;)if(this.shapeModifiers[e].isAnimatedWithShape(t))return!0;return!1},renderModifiers:function(){if(this.shapeModifiers.length){var t,e=this.shapes.length;for(t=0;t<e;t+=1)this.shapes[t].sh.reset();e=this.shapeModifiers.length;var n;for(t=e-1;t>=0&&(n=this.shapeModifiers[t].processShapes(this._isFirstFrame),!n);t-=1);}},searchProcessedElement:function(t){for(var e=this.processedElements,n=0,i=e.length;n<i;){if(e[n].elem===t)return e[n].pos;n+=1}return 0},addProcessedElement:function(t,e){for(var n=this.processedElements,i=n.length;i;)if(i-=1,n[i].elem===t){n[i].pos=e;return}n.push(new mi(t,e))},prepareFrame:function(t){this.prepareRenderableFrame(t),this.prepareProperties(t,this.isInRange)}};function xe(){}xe.prototype.initElement=function(t,e,n){this.lettersChangedFlag=!0,this.initFrame(),this.initBaseData(t,e,n),this.textProperty=new ae(this,t.t,this.dynamicProperties),this.textAnimator=new qt(t.t,this.renderType,this),this.initTransform(t,e,n),this.initHierarchy(),this.initRenderable(),this.initRendererElement(),this.createContainerElements(),this.createRenderableComponents(),this.createContent(),this.hide(),this.textAnimator.searchProperties(this.dynamicProperties)},xe.prototype.prepareFrame=function(t){this._mdf=!1,this.prepareRenderableFrame(t),this.prepareProperties(t,this.isInRange),(this.textProperty._mdf||this.textProperty._isFirstFrame)&&(this.buildNewText(),this.textProperty._isFirstFrame=!1,this.textProperty._mdf=!1)},xe.prototype.createPathShape=function(t,e){var n,i=e.length,s,r="";for(n=0;n<i;n+=1)s=e[n].ks.k,r+=Ct(s,s.i.length,!0,t);return r},xe.prototype.updateDocumentData=function(t,e){this.textProperty.updateDocumentData(t,e)},xe.prototype.canResizeFont=function(t){this.textProperty.canResizeFont(t)},xe.prototype.setMinimumFontSize=function(t){this.textProperty.setMinimumFontSize(t)},xe.prototype.applyTextPropertiesToMatrix=function(t,e,n,i,s){switch(t.ps&&e.translate(t.ps[0],t.ps[1]+t.ascent,0),e.translate(0,-t.ls,0),t.j){case 1:e.translate(t.justifyOffset+(t.boxWidth-t.lineWidths[n]),0,0);break;case 2:e.translate(t.justifyOffset+(t.boxWidth-t.lineWidths[n])/2,0,0)}e.translate(i,s,0)},xe.prototype.buildColor=function(t){return"rgb("+Math.round(t[0]*255)+","+Math.round(t[1]*255)+","+Math.round(t[2]*255)+")"},xe.prototype.emptyProp=new be,xe.prototype.destroy=function(){};function Te(){}P([Ye,nn,en,Xe,sn],Te),Te.prototype.initElement=function(t,e,n){this.initFrame(),this.initBaseData(t,e,n),this.initTransform(t,e,n),this.initRenderable(),this.initHierarchy(),this.initRendererElement(),this.createContainerElements(),this.createRenderableComponents(),(this.data.xt||!e.progressiveLoad)&&this.buildAllItems(),this.hide()},Te.prototype.prepareFrame=function(t){if(this._mdf=!1,this.prepareRenderableFrame(t),this.prepareProperties(t,this.isInRange),!(!this.isInRange&&!this.data.xt)){if(this.tm._placeholder)this.renderedFrame=t/this.data.sr;else{var e=this.tm.v;e===this.data.op&&(e=this.data.op-1),this.renderedFrame=e}var n,i=this.elements.length;for(this.completeLayers||this.checkLayers(this.renderedFrame),n=i-1;n>=0;n-=1)(this.completeLayers||this.elements[n])&&(this.elements[n].prepareFrame(this.renderedFrame-this.layers[n].st),this.elements[n]._mdf&&(this._mdf=!0))}},Te.prototype.renderInnerContent=function(){var t,e=this.layers.length;for(t=0;t<e;t+=1)(this.completeLayers||this.elements[t])&&this.elements[t].renderFrame()},Te.prototype.setElements=function(t){this.elements=t},Te.prototype.getElements=function(){return this.elements},Te.prototype.destroyElements=function(){var t,e=this.layers.length;for(t=0;t<e;t+=1)this.elements[t]&&this.elements[t].destroy()},Te.prototype.destroy=function(){this.destroyElements(),this.destroyBaseElement()};function ln(t,e,n){this.assetData=e.getAssetData(t.refId),this.initElement(t,e,n),this.sourceRect={top:0,left:0,width:this.assetData.w,height:this.assetData.h}}P([Ye,nn,on,en,Xe,sn],ln),ln.prototype.createContent=function(){var t=this.globalData.getAssetsPath(this.assetData);this.innerElem=Z("image"),this.innerElem.setAttribute("width",this.assetData.w+"px"),this.innerElem.setAttribute("height",this.assetData.h+"px"),this.innerElem.setAttribute("preserveAspectRatio",this.assetData.pr||this.globalData.renderConfig.imagePreserveAspectRatio),this.innerElem.setAttributeNS("http://www.w3.org/1999/xlink","href",t),this.layerElement.appendChild(this.innerElem)},ln.prototype.sourceRectAtTime=function(){return this.sourceRect};function xn(t,e,n){this.initElement(t,e,n)}P([ln],xn),xn.prototype.createContent=function(){var t=Z("rect");t.setAttribute("width",this.data.sw),t.setAttribute("height",this.data.sh),t.setAttribute("fill",this.data.sc),this.layerElement.appendChild(t)};function ce(t,e,n){this.initFrame(),this.initRenderable(),this.assetData=e.getAssetData(t.refId),this.initBaseData(t,e,n),this._isPlaying=!1,this._canPlay=!1;var i=this.globalData.getAssetsPath(this.assetData);this.audio=this.globalData.audioController.createAudio(i),this._currentTime=0,this.globalData.audioController.addAudio(this),this.tm=t.tm?q.getProp(this,t.tm,0,e.frameRate,this):{_placeholder:!0}}ce.prototype.prepareFrame=function(t){if(this.prepareRenderableFrame(t,!0),this.prepareProperties(t,!0),this.tm._placeholder)this._currentTime=t/this.data.sr;else{var e=this.tm.v;this._currentTime=e}},P([bn,Ye,Xe],ce),ce.prototype.renderFrame=function(){this.isInRange&&this._canPlay&&(this._isPlaying?(!this.audio.playing()||Math.abs(this._currentTime/this.globalData.frameRate-this.audio.seek())>.1)&&this.audio.seek(this._currentTime/this.globalData.frameRate):(this.audio.play(),this.audio.seek(this._currentTime/this.globalData.frameRate),this._isPlaying=!0))},ce.prototype.show=function(){},ce.prototype.hide=function(){this.audio.pause(),this._isPlaying=!1},ce.prototype.pause=function(){this.audio.pause(),this._isPlaying=!1,this._canPlay=!1},ce.prototype.resume=function(){this._canPlay=!0},ce.prototype.setRate=function(t){this.audio.rate(t)},ce.prototype.volume=function(t){this.audio.volume(t)},ce.prototype.getBaseElement=function(){return null},ce.prototype.destroy=function(){},ce.prototype.sourceRectAtTime=function(){},ce.prototype.initExpressions=function(){};function On(t,e,n){this.layers=t.layers,this.supports3d=!0,this.completeLayers=!1,this.pendingElements=[],this.elements=this.layers?rt(this.layers.length):[],this.initElement(t,e,n),this.tm=t.tm?q.getProp(this,t.tm,0,e.frameRate,this):{_placeholder:!0}}P([ee,Te,on],On);function Qe(t,e,n){this.textSpans=[],this.renderType="svg",this.initElement(t,e,n)}P([Ye,nn,on,en,Xe,sn,xe],Qe),Qe.prototype.createContent=function(){this.data.singleShape&&!this.globalData.fontManager.chars&&(this.textContainer=Z("text"))},Qe.prototype.buildTextContents=function(t){for(var e=0,n=t.length,i=[],s="";e<n;)t[e]==="\r"||t[e]===""?(i.push(s),s=""):s+=t[e],e+=1;return i.push(s),i},Qe.prototype.buildNewText=function(){var t,e,n=this.textProperty.currentData;this.renderedLetters=rt(n?n.l.length:0),n.fc?this.layerElement.setAttribute("fill",this.buildColor(n.fc)):this.layerElement.setAttribute("fill","rgba(0,0,0,0)"),n.sc&&(this.layerElement.setAttribute("stroke",this.buildColor(n.sc)),this.layerElement.setAttribute("stroke-width",n.sw)),this.layerElement.setAttribute("font-size",n.finalSize);var i=this.globalData.fontManager.getFontByName(n.f);if(i.fClass)this.layerElement.setAttribute("class",i.fClass);else{this.layerElement.setAttribute("font-family",i.fFamily);var s=n.fWeight,r=n.fStyle;this.layerElement.setAttribute("font-style",r),this.layerElement.setAttribute("font-weight",s)}this.layerElement.setAttribute("aria-label",n.t);var c=n.l||[],M=!!this.globalData.fontManager.chars;e=c.length;var m,T=this.mHelper,g,R="",b=this.data.singleShape,F=0,B=0,y=!0,L=n.tr*.001*n.finalSize;if(b&&!M&&!n.sz){var f=this.textContainer,l="start";switch(n.j){case 1:l="end";break;case 2:l="middle";break;default:l="start"}f.setAttribute("text-anchor",l),f.setAttribute("letter-spacing",L);var a=this.buildTextContents(n.finalText);for(e=a.length,B=n.ps?n.ps[1]+n.ascent:0,t=0;t<e;t+=1)m=this.textSpans[t]||Z("tspan"),m.textContent=a[t],m.setAttribute("x",0),m.setAttribute("y",B),m.style.display="inherit",f.appendChild(m),this.textSpans[t]=m,B+=n.finalLineHeight;this.layerElement.appendChild(f)}else{var o=this.textSpans.length,h,u;for(t=0;t<e;t+=1)(!M||!b||t===0)&&(m=o>t?this.textSpans[t]:Z(M?"path":"text"),o<=t&&(m.setAttribute("stroke-linecap","butt"),m.setAttribute("stroke-linejoin","round"),m.setAttribute("stroke-miterlimit","4"),this.textSpans[t]=m,this.layerElement.appendChild(m)),m.style.display="inherit"),T.reset(),T.scale(n.finalSize/100,n.finalSize/100),b&&(c[t].n&&(F=-L,B+=n.yOffset,B+=y?1:0,y=!1),this.applyTextPropertiesToMatrix(n,T,c[t].line,F,B),F+=c[t].l||0,F+=L),M?(u=this.globalData.fontManager.getCharData(n.finalText[t],i.fStyle,this.globalData.fontManager.getFontByName(n.f).fFamily),h=u&&u.data||{},g=h.shapes?h.shapes[0].it:[],b?R+=this.createPathShape(T,g):m.setAttribute("d",this.createPathShape(T,g))):(b&&m.setAttribute("transform","translate("+T.props[12]+","+T.props[13]+")"),m.textContent=c[t].val,m.setAttributeNS("http://www.w3.org/XML/1998/namespace","xml:space","preserve"));b&&m&&m.setAttribute("d",R)}for(;t<this.textSpans.length;)this.textSpans[t].style.display="none",t+=1;this._sizeChanged=!0},Qe.prototype.sourceRectAtTime=function(){if(this.prepareFrame(this.comp.renderedFrame-this.data.st),this.renderInnerContent(),this._sizeChanged){this._sizeChanged=!1;var t=this.layerElement.getBBox();this.bbox={top:t.y,left:t.x,width:t.width,height:t.height}}return this.bbox},Qe.prototype.renderInnerContent=function(){if(!this.data.singleShape&&(this.textAnimator.getMeasures(this.textProperty.currentData,this.lettersChangedFlag),this.lettersChangedFlag||this.textAnimator.lettersChangedFlag)){this._sizeChanged=!0;var t,e,n=this.textAnimator.renderedLetters,i=this.textProperty.currentData.l;e=i.length;var s,r;for(t=0;t<e;t+=1)i[t].n||(s=n[t],r=this.textSpans[t],s._mdf.m&&r.setAttribute("transform",s.m),s._mdf.o&&r.setAttribute("opacity",s.o),s._mdf.sw&&r.setAttribute("stroke-width",s.sw),s._mdf.sc&&r.setAttribute("stroke",s.sc),s._mdf.fc&&r.setAttribute("fill",s.fc))}};function Xt(t,e,n){this.shapes=[],this.shapesData=t.shapes,this.stylesList=[],this.shapeModifiers=[],this.itemsData=[],this.processedElements=[],this.animatedContents=[],this.initElement(t,e,n),this.prevViewData=[]}P([Ye,nn,on,Rn,en,Xe,sn],Xt),Xt.prototype.initSecondaryElement=function(){},Xt.prototype.identityMatrix=new A,Xt.prototype.buildExpressionInterface=function(){},Xt.prototype.createContent=function(){this.searchShapes(this.shapesData,this.itemsData,this.prevViewData,this.layerElement,0,[],!0),this.filterUniqueShapes()},Xt.prototype.filterUniqueShapes=function(){var t,e=this.shapes.length,n,i,s=this.stylesList.length,r,c=[],M=!1;for(i=0;i<s;i+=1){for(r=this.stylesList[i],M=!1,c.length=0,t=0;t<e;t+=1)n=this.shapes[t],n.styles.indexOf(r)!==-1&&(c.push(n),M=n._isAnimated||M);c.length>1&&M&&this.setShapesAsAnimated(c)}},Xt.prototype.setShapesAsAnimated=function(t){var e,n=t.length;for(e=0;e<n;e+=1)t[e].setAsAnimated()},Xt.prototype.createStyleElement=function(t,e){var n,i=new Tn(t,e),s=i.pElem;return t.ty==="st"?n=new zn(this,t,i):t.ty==="fl"?n=new Bn(this,t,i):(t.ty==="gf"||t.ty==="gs")&&(n=new(t.ty==="gf"?rn:Vn)(this,t,i),this.globalData.defs.appendChild(n.gf),n.maskId&&(this.globalData.defs.appendChild(n.ms),this.globalData.defs.appendChild(n.of),s.setAttribute("mask","url("+At+"#"+n.maskId+")"))),(t.ty==="st"||t.ty==="gs")&&(s.setAttribute("stroke-linecap",x[t.lc||2]),s.setAttribute("stroke-linejoin",C[t.lj||2]),s.setAttribute("fill-opacity","0"),t.lj===1&&s.setAttribute("stroke-miterlimit",t.ml)),t.r===2&&s.setAttribute("fill-rule","evenodd"),t.ln&&s.setAttribute("id",t.ln),t.cl&&s.setAttribute("class",t.cl),t.bm&&(s.style["mix-blend-mode"]=p(t.bm)),this.stylesList.push(i),this.addToAnimatedContents(t,n),n},Xt.prototype.createGroupElement=function(t){var e=new vi;return t.ln&&e.gr.setAttribute("id",t.ln),t.cl&&e.gr.setAttribute("class",t.cl),t.bm&&(e.gr.style["mix-blend-mode"]=p(t.bm)),e},Xt.prototype.createTransformElement=function(t,e){var n=ht.getTransformProperty(this,t,this),i=new gi(n,n.o,e);return this.addToAnimatedContents(t,i),i},Xt.prototype.createShapeElement=function(t,e,n){var i=4;t.ty==="rc"?i=5:t.ty==="el"?i=6:t.ty==="sr"&&(i=7);var s=new In(e,n,pt.getShapeProp(this,t,i,this));return this.shapes.push(s),this.addShapeToModifiers(s),this.addToAnimatedContents(t,s),s},Xt.prototype.addToAnimatedContents=function(t,e){for(var n=0,i=this.animatedContents.length;n<i;){if(this.animatedContents[n].element===e)return;n+=1}this.animatedContents.push({fn:wi.createRenderFunction(t),element:e,data:t})},Xt.prototype.setElementStyles=function(t){var e=t.styles,n,i=this.stylesList.length;for(n=0;n<i;n+=1)this.stylesList[n].closed||e.push(this.stylesList[n])},Xt.prototype.reloadShapes=function(){this._isFirstFrame=!0;var t,e=this.itemsData.length;for(t=0;t<e;t+=1)this.prevViewData[t]=this.itemsData[t];for(this.searchShapes(this.shapesData,this.itemsData,this.prevViewData,this.layerElement,0,[],!0),this.filterUniqueShapes(),e=this.dynamicProperties.length,t=0;t<e;t+=1)this.dynamicProperties[t].getValue();this.renderModifiers()},Xt.prototype.searchShapes=function(t,e,n,i,s,r,c){var M=[].concat(r),m,T=t.length-1,g,R,b=[],F=[],B,y,L;for(m=T;m>=0;m-=1){if(L=this.searchProcessedElement(t[m]),L?e[m]=n[L-1]:t[m]._render=c,t[m].ty==="fl"||t[m].ty==="st"||t[m].ty==="gf"||t[m].ty==="gs")L?e[m].style.closed=!1:e[m]=this.createStyleElement(t[m],s),t[m]._render&&e[m].style.pElem.parentNode!==i&&i.appendChild(e[m].style.pElem),b.push(e[m].style);else if(t[m].ty==="gr"){if(!L)e[m]=this.createGroupElement(t[m]);else for(R=e[m].it.length,g=0;g<R;g+=1)e[m].prevViewData[g]=e[m].it[g];this.searchShapes(t[m].it,e[m].it,e[m].prevViewData,e[m].gr,s+1,M,c),t[m]._render&&e[m].gr.parentNode!==i&&i.appendChild(e[m].gr)}else t[m].ty==="tr"?(L||(e[m]=this.createTransformElement(t[m],i)),B=e[m].transform,M.push(B)):t[m].ty==="sh"||t[m].ty==="rc"||t[m].ty==="el"||t[m].ty==="sr"?(L||(e[m]=this.createShapeElement(t[m],M,s)),this.setElementStyles(e[m])):t[m].ty==="tm"||t[m].ty==="rd"||t[m].ty==="ms"||t[m].ty==="pb"?(L?(y=e[m],y.closed=!1):(y=ut.getModifier(t[m].ty),y.init(this,t[m]),e[m]=y,this.shapeModifiers.push(y)),F.push(y)):t[m].ty==="rp"&&(L?(y=e[m],y.closed=!0):(y=ut.getModifier(t[m].ty),e[m]=y,y.init(this,t,m,e),this.shapeModifiers.push(y),c=!1),F.push(y));this.addProcessedElement(t[m],m+1)}for(T=b.length,m=0;m<T;m+=1)b[m].closed=!0;for(T=F.length,m=0;m<T;m+=1)F[m].closed=!0},Xt.prototype.renderInnerContent=function(){this.renderModifiers();var t,e=this.stylesList.length;for(t=0;t<e;t+=1)this.stylesList[t].reset();for(this.renderShape(),t=0;t<e;t+=1)(this.stylesList[t]._mdf||this._isFirstFrame)&&(this.stylesList[t].msElem&&(this.stylesList[t].msElem.setAttribute("d",this.stylesList[t].d),this.stylesList[t].d="M0 0"+this.stylesList[t].d),this.stylesList[t].pElem.setAttribute("d",this.stylesList[t].d||"M0 0"))},Xt.prototype.renderShape=function(){var t,e=this.animatedContents.length,n;for(t=0;t<e;t+=1)n=this.animatedContents[t],(this._isFirstFrame||n.element._isAnimated)&&n.data!==!0&&n.fn(n.data,n.element,this._isFirstFrame)},Xt.prototype.destroy=function(){this.destroyBaseElement(),this.shapesData=null,this.itemsData=null};function _i(t,e){this.filterManager=e;var n=Z("feColorMatrix");if(n.setAttribute("type","matrix"),n.setAttribute("color-interpolation-filters","linearRGB"),n.setAttribute("values","0.3333 0.3333 0.3333 0 0 0.3333 0.3333 0.3333 0 0 0.3333 0.3333 0.3333 0 0 0 0 0 1 0"),n.setAttribute("result","f1"),t.appendChild(n),n=Z("feColorMatrix"),n.setAttribute("type","matrix"),n.setAttribute("color-interpolation-filters","sRGB"),n.setAttribute("values","1 0 0 0 0 0 1 0 0 0 0 0 1 0 0 0 0 0 1 0"),n.setAttribute("result","f2"),t.appendChild(n),this.matrixFilter=n,e.effectElements[2].p.v!==100||e.effectElements[2].p.k){var i=Z("feMerge");t.appendChild(i);var s=Z("feMergeNode");s.setAttribute("in","SourceGraphic"),i.appendChild(s),s=Z("feMergeNode"),s.setAttribute("in","f2"),i.appendChild(s)}}_i.prototype.renderFrame=function(t){if(t||this.filterManager._mdf){var e=this.filterManager.effectElements[0].p.v,n=this.filterManager.effectElements[1].p.v,i=this.filterManager.effectElements[2].p.v/100;this.matrixFilter.setAttribute("values",n[0]-e[0]+" 0 0 0 "+e[0]+" "+(n[1]-e[1])+" 0 0 0 "+e[1]+" "+(n[2]-e[2])+" 0 0 0 "+e[2]+" 0 0 0 "+i+" 0")}};function bi(t,e){this.filterManager=e;var n=Z("feColorMatrix");n.setAttribute("type","matrix"),n.setAttribute("color-interpolation-filters","sRGB"),n.setAttribute("values","1 0 0 0 0 0 1 0 0 0 0 0 1 0 0 0 0 0 1 0"),t.appendChild(n),this.matrixFilter=n}bi.prototype.renderFrame=function(t){if(t||this.filterManager._mdf){var e=this.filterManager.effectElements[2].p.v,n=this.filterManager.effectElements[6].p.v;this.matrixFilter.setAttribute("values","0 0 0 0 "+e[0]+" 0 0 0 0 "+e[1]+" 0 0 0 0 "+e[2]+" 0 0 0 "+n+" 0")}};function xi(t,e){t.setAttribute("x","-100%"),t.setAttribute("y","-100%"),t.setAttribute("width","300%"),t.setAttribute("height","300%"),this.filterManager=e;var n=Z("feGaussianBlur");t.appendChild(n),this.feGaussianBlur=n}xi.prototype.renderFrame=function(t){if(t||this.filterManager._mdf){var e=this.filterManager.effectElements[0].p.v*.3,n=this.filterManager.effectElements[1].p.v,i=n==3?0:e,s=n==2?0:e;this.feGaussianBlur.setAttribute("stdDeviation",i+" "+s);var r=this.filterManager.effectElements[2].p.v==1?"wrap":"duplicate";this.feGaussianBlur.setAttribute("edgeMode",r)}};function qn(t,e){this.initialized=!1,this.filterManager=e,this.elem=t,this.paths=[]}qn.prototype.initialize=function(){var t=this.elem.layerElement.children||this.elem.layerElement.childNodes,e,n,i,s;for(this.filterManager.effectElements[1].p.v===1?(s=this.elem.maskManager.masksProperties.length,i=0):(i=this.filterManager.effectElements[0].p.v-1,s=i+1),n=Z("g"),n.setAttribute("fill","none"),n.setAttribute("stroke-linecap","round"),n.setAttribute("stroke-dashoffset",1);i<s;i+=1)e=Z("path"),n.appendChild(e),this.paths.push({p:e,m:i});if(this.filterManager.effectElements[10].p.v===3){var r=Z("mask"),c=$t();r.setAttribute("id",c),r.setAttribute("mask-type","alpha"),r.appendChild(n),this.elem.globalData.defs.appendChild(r);var M=Z("g");for(M.setAttribute("mask","url("+At+"#"+c+")");t[0];)M.appendChild(t[0]);this.elem.layerElement.appendChild(M),this.masker=r,n.setAttribute("stroke","#fff")}else if(this.filterManager.effectElements[10].p.v===1||this.filterManager.effectElements[10].p.v===2){if(this.filterManager.effectElements[10].p.v===2)for(t=this.elem.layerElement.children||this.elem.layerElement.childNodes;t.length;)this.elem.layerElement.removeChild(t[0]);this.elem.layerElement.appendChild(n),this.elem.layerElement.removeAttribute("mask"),n.setAttribute("stroke","#fff")}this.initialized=!0,this.pathMasker=n},qn.prototype.renderFrame=function(t){this.initialized||this.initialize();var e,n=this.paths.length,i,s;for(e=0;e<n;e+=1)if(this.paths[e].m!==-1&&(i=this.elem.maskManager.viewData[this.paths[e].m],s=this.paths[e].p,(t||this.filterManager._mdf||i.prop._mdf)&&s.setAttribute("d",i.lastPath),t||this.filterManager.effectElements[9].p._mdf||this.filterManager.effectElements[4].p._mdf||this.filterManager.effectElements[7].p._mdf||this.filterManager.effectElements[8].p._mdf||i.prop._mdf)){var r;if(this.filterManager.effectElements[7].p.v!==0||this.filterManager.effectElements[8].p.v!==100){var c=Math.min(this.filterManager.effectElements[7].p.v,this.filterManager.effectElements[8].p.v)*.01,M=Math.max(this.filterManager.effectElements[7].p.v,this.filterManager.effectElements[8].p.v)*.01,m=s.getTotalLength();r="0 0 0 "+m*c+" ";for(var T=m*(M-c),g=1+this.filterManager.effectElements[4].p.v*2*this.filterManager.effectElements[9].p.v*.01,R=Math.floor(T/g),b=0;b<R;b+=1)r+="1 "+this.filterManager.effectElements[4].p.v*2*this.filterManager.effectElements[9].p.v*.01+" ";r+="0 "+m*10+" 0 0"}else r="1 "+this.filterManager.effectElements[4].p.v*2*this.filterManager.effectElements[9].p.v*.01;s.setAttribute("stroke-dasharray",r)}if((t||this.filterManager.effectElements[4].p._mdf)&&this.pathMasker.setAttribute("stroke-width",this.filterManager.effectElements[4].p.v*2),(t||this.filterManager.effectElements[6].p._mdf)&&this.pathMasker.setAttribute("opacity",this.filterManager.effectElements[6].p.v),(this.filterManager.effectElements[10].p.v===1||this.filterManager.effectElements[10].p.v===2)&&(t||this.filterManager.effectElements[3].p._mdf)){var F=this.filterManager.effectElements[3].p.v;this.pathMasker.setAttribute("stroke","rgb("+Zt(F[0]*255)+","+Zt(F[1]*255)+","+Zt(F[2]*255)+")")}};function Ci(t,e){this.filterManager=e;var n=Z("feColorMatrix");n.setAttribute("type","matrix"),n.setAttribute("color-interpolation-filters","linearRGB"),n.setAttribute("values","0.3333 0.3333 0.3333 0 0 0.3333 0.3333 0.3333 0 0 0.3333 0.3333 0.3333 0 0 0 0 0 1 0"),n.setAttribute("result","f1"),t.appendChild(n);var i=Z("feComponentTransfer");i.setAttribute("color-interpolation-filters","sRGB"),t.appendChild(i),this.matrixFilter=i;var s=Z("feFuncR");s.setAttribute("type","table"),i.appendChild(s),this.feFuncR=s;var r=Z("feFuncG");r.setAttribute("type","table"),i.appendChild(r),this.feFuncG=r;var c=Z("feFuncB");c.setAttribute("type","table"),i.appendChild(c),this.feFuncB=c}Ci.prototype.renderFrame=function(t){if(t||this.filterManager._mdf){var e=this.filterManager.effectElements[0].p.v,n=this.filterManager.effectElements[1].p.v,i=this.filterManager.effectElements[2].p.v,s=i[0]+" "+n[0]+" "+e[0],r=i[1]+" "+n[1]+" "+e[1],c=i[2]+" "+n[2]+" "+e[2];this.feFuncR.setAttribute("tableValues",s),this.feFuncG.setAttribute("tableValues",r),this.feFuncB.setAttribute("tableValues",c)}};function Cn(t,e){this.filterManager=e;var n=this.filterManager.effectElements,i=Z("feComponentTransfer");(n[10].p.k||n[10].p.v!==0||n[11].p.k||n[11].p.v!==1||n[12].p.k||n[12].p.v!==1||n[13].p.k||n[13].p.v!==0||n[14].p.k||n[14].p.v!==1)&&(this.feFuncR=this.createFeFunc("feFuncR",i)),(n[17].p.k||n[17].p.v!==0||n[18].p.k||n[18].p.v!==1||n[19].p.k||n[19].p.v!==1||n[20].p.k||n[20].p.v!==0||n[21].p.k||n[21].p.v!==1)&&(this.feFuncG=this.createFeFunc("feFuncG",i)),(n[24].p.k||n[24].p.v!==0||n[25].p.k||n[25].p.v!==1||n[26].p.k||n[26].p.v!==1||n[27].p.k||n[27].p.v!==0||n[28].p.k||n[28].p.v!==1)&&(this.feFuncB=this.createFeFunc("feFuncB",i)),(n[31].p.k||n[31].p.v!==0||n[32].p.k||n[32].p.v!==1||n[33].p.k||n[33].p.v!==1||n[34].p.k||n[34].p.v!==0||n[35].p.k||n[35].p.v!==1)&&(this.feFuncA=this.createFeFunc("feFuncA",i)),(this.feFuncR||this.feFuncG||this.feFuncB||this.feFuncA)&&(i.setAttribute("color-interpolation-filters","sRGB"),t.appendChild(i),i=Z("feComponentTransfer")),(n[3].p.k||n[3].p.v!==0||n[4].p.k||n[4].p.v!==1||n[5].p.k||n[5].p.v!==1||n[6].p.k||n[6].p.v!==0||n[7].p.k||n[7].p.v!==1)&&(i.setAttribute("color-interpolation-filters","sRGB"),t.appendChild(i),this.feFuncRComposed=this.createFeFunc("feFuncR",i),this.feFuncGComposed=this.createFeFunc("feFuncG",i),this.feFuncBComposed=this.createFeFunc("feFuncB",i))}Cn.prototype.createFeFunc=function(t,e){var n=Z(t);return n.setAttribute("type","table"),e.appendChild(n),n},Cn.prototype.getTableValue=function(t,e,n,i,s){for(var r=0,c=256,M,m=Math.min(t,e),T=Math.max(t,e),g=Array.call(null,{length:c}),R,b=0,F=s-i,B=e-t;r<=256;)M=r/256,M<=m?R=B<0?s:i:M>=T?R=B<0?i:s:R=i+F*Math.pow((M-t)/B,1/n),g[b]=R,b+=1,r+=256/(c-1);return g.join(" ")},Cn.prototype.renderFrame=function(t){if(t||this.filterManager._mdf){var e,n=this.filterManager.effectElements;this.feFuncRComposed&&(t||n[3].p._mdf||n[4].p._mdf||n[5].p._mdf||n[6].p._mdf||n[7].p._mdf)&&(e=this.getTableValue(n[3].p.v,n[4].p.v,n[5].p.v,n[6].p.v,n[7].p.v),this.feFuncRComposed.setAttribute("tableValues",e),this.feFuncGComposed.setAttribute("tableValues",e),this.feFuncBComposed.setAttribute("tableValues",e)),this.feFuncR&&(t||n[10].p._mdf||n[11].p._mdf||n[12].p._mdf||n[13].p._mdf||n[14].p._mdf)&&(e=this.getTableValue(n[10].p.v,n[11].p.v,n[12].p.v,n[13].p.v,n[14].p.v),this.feFuncR.setAttribute("tableValues",e)),this.feFuncG&&(t||n[17].p._mdf||n[18].p._mdf||n[19].p._mdf||n[20].p._mdf||n[21].p._mdf)&&(e=this.getTableValue(n[17].p.v,n[18].p.v,n[19].p.v,n[20].p.v,n[21].p.v),this.feFuncG.setAttribute("tableValues",e)),this.feFuncB&&(t||n[24].p._mdf||n[25].p._mdf||n[26].p._mdf||n[27].p._mdf||n[28].p._mdf)&&(e=this.getTableValue(n[24].p.v,n[25].p.v,n[26].p.v,n[27].p.v,n[28].p.v),this.feFuncB.setAttribute("tableValues",e)),this.feFuncA&&(t||n[31].p._mdf||n[32].p._mdf||n[33].p._mdf||n[34].p._mdf||n[35].p._mdf)&&(e=this.getTableValue(n[31].p.v,n[32].p.v,n[33].p.v,n[34].p.v,n[35].p.v),this.feFuncA.setAttribute("tableValues",e))}};function ki(t,e){var n=e.container.globalData.renderConfig.filterSize;t.setAttribute("x",n.x),t.setAttribute("y",n.y),t.setAttribute("width",n.width),t.setAttribute("height",n.height),this.filterManager=e;var i=Z("feGaussianBlur");i.setAttribute("in","SourceAlpha"),i.setAttribute("result","drop_shadow_1"),i.setAttribute("stdDeviation","0"),this.feGaussianBlur=i,t.appendChild(i);var s=Z("feOffset");s.setAttribute("dx","25"),s.setAttribute("dy","0"),s.setAttribute("in","drop_shadow_1"),s.setAttribute("result","drop_shadow_2"),this.feOffset=s,t.appendChild(s);var r=Z("feFlood");r.setAttribute("flood-color","#00ff00"),r.setAttribute("flood-opacity","1"),r.setAttribute("result","drop_shadow_3"),this.feFlood=r,t.appendChild(r);var c=Z("feComposite");c.setAttribute("in","drop_shadow_3"),c.setAttribute("in2","drop_shadow_2"),c.setAttribute("operator","in"),c.setAttribute("result","drop_shadow_4"),t.appendChild(c);var M=Z("feMerge");t.appendChild(M);var m=Z("feMergeNode");M.appendChild(m),m=Z("feMergeNode"),m.setAttribute("in","SourceGraphic"),this.feMergeNode=m,this.feMerge=M,this.originalNodeAdded=!1,M.appendChild(m)}ki.prototype.renderFrame=function(t){if(t||this.filterManager._mdf){if((t||this.filterManager.effectElements[4].p._mdf)&&this.feGaussianBlur.setAttribute("stdDeviation",this.filterManager.effectElements[4].p.v/4),t||this.filterManager.effectElements[0].p._mdf){var e=this.filterManager.effectElements[0].p.v;this.feFlood.setAttribute("flood-color",D(Math.round(e[0]*255),Math.round(e[1]*255),Math.round(e[2]*255)))}if((t||this.filterManager.effectElements[1].p._mdf)&&this.feFlood.setAttribute("flood-opacity",this.filterManager.effectElements[1].p.v/255),t||this.filterManager.effectElements[2].p._mdf||this.filterManager.effectElements[3].p._mdf){var n=this.filterManager.effectElements[3].p.v,i=(this.filterManager.effectElements[2].p.v-90)*Pt,s=n*Math.cos(i),r=n*Math.sin(i);this.feOffset.setAttribute("dx",s),this.feOffset.setAttribute("dy",r)}}};var cn=[];function hn(t,e,n){this.initialized=!1,this.filterManager=e,this.filterElem=t,this.elem=n,n.matteElement=Z("g"),n.matteElement.appendChild(n.layerElement),n.matteElement.appendChild(n.transformedElement),n.baseElement=n.matteElement}hn.prototype.findSymbol=function(t){for(var e=0,n=cn.length;e<n;){if(cn[e]===t)return cn[e];e+=1}return null},hn.prototype.replaceInParent=function(t,e){var n=t.layerElement.parentNode;if(n){for(var i=n.children,s=0,r=i.length;s<r&&i[s]!==t.layerElement;)s+=1;var c;s<=r-2&&(c=i[s+1]);var M=Z("use");M.setAttribute("href","#"+e),c?n.insertBefore(M,c):n.appendChild(M)}},hn.prototype.setElementAsMask=function(t,e){if(!this.findSymbol(e)){var n=$t(),i=Z("mask");i.setAttribute("id",e.layerId),i.setAttribute("mask-type","alpha"),cn.push(e);var s=t.globalData.defs;s.appendChild(i);var r=Z("symbol");r.setAttribute("id",n),this.replaceInParent(e,n),r.appendChild(e.layerElement),s.appendChild(r);var c=Z("use");c.setAttribute("href","#"+n),i.appendChild(c),e.data.hd=!1,e.show()}t.setMatte(e.layerId)},hn.prototype.initialize=function(){for(var t=this.filterManager.effectElements[0].p.v,e=this.elem.comp.elements,n=0,i=e.length;n<i;)e[n]&&e[n].data.ind===t&&this.setElementAsMask(this.elem,e[n]),n+=1;this.initialized=!0},hn.prototype.renderFrame=function(){this.initialized||this.initialize()};function Ai(){}var Yt=(function(){var t={},e=[],n=0,i=0,s=0,r=!0,c=!1;function M(_){for(var d=0,w=_.target;d<i;)e[d].animation===w&&(e.splice(d,1),d-=1,i-=1,w.isPaused||R()),d+=1}function m(_,d){if(!_)return null;for(var w=0;w<i;){if(e[w].elem===_&&e[w].elem!==null)return e[w].animation;w+=1}var O=new yt;return b(O,_),O.setData(_,d),O}function T(){var _,d=e.length,w=[];for(_=0;_<d;_+=1)w.push(e[_].animation);return w}function g(){s+=1,at()}function R(){s-=1}function b(_,d){_.addEventListener("destroy",M),_.addEventListener("_active",g),_.addEventListener("_idle",R),e.push({elem:d,animation:_}),i+=1}function F(_){var d=new yt;return b(d,null),d.setParams(_),d}function B(_,d){for(var w=0;w<i;w+=1)e[w].animation.setSpeed(_,d)}function y(_,d){for(var w=0;w<i;w+=1)e[w].animation.setDirection(_,d)}function L(_){for(var d=0;d<i;d+=1)e[d].animation.play(_)}function f(_){for(var d=_-n,w=0;w<i;w+=1)e[w].animation.advanceTime(d);n=_,s&&!c?vt.requestAnimationFrame(f):r=!0}function l(_){n=_,vt.requestAnimationFrame(f)}function a(_){for(var d=0;d<i;d+=1)e[d].animation.pause(_)}function o(_,d,w){for(var O=0;O<i;O+=1)e[O].animation.goToAndStop(_,d,w)}function h(_){for(var d=0;d<i;d+=1)e[d].animation.stop(_)}function u(_){for(var d=0;d<i;d+=1)e[d].animation.togglePause(_)}function v(_){for(var d=i-1;d>=0;d-=1)e[d].animation.destroy(_)}function z(_,d,w){var O=[].concat([].slice.call(document.getElementsByClassName("lottie")),[].slice.call(document.getElementsByClassName("bodymovin"))),nt,G=O.length;for(nt=0;nt<G;nt+=1)w&&O[nt].setAttribute("data-bm-type",w),m(O[nt],_);if(d&&G===0){w||(w="svg");var _t=document.getElementsByTagName("body")[0];_t.innerText="";var Mt=zt("div");Mt.style.width="100%",Mt.style.height="100%",Mt.setAttribute("data-bm-type",w),_t.appendChild(Mt),m(Mt,_)}}function Q(){for(var _=0;_<i;_+=1)e[_].animation.resize()}function at(){!c&&s&&r&&(vt.requestAnimationFrame(l),r=!1)}function lt(){c=!0}function it(){c=!1,at()}function X(_,d){for(var w=0;w<i;w+=1)e[w].animation.setVolume(_,d)}function W(_){for(var d=0;d<i;d+=1)e[d].animation.mute(_)}function K(_){for(var d=0;d<i;d+=1)e[d].animation.unmute(_)}return t.registerAnimation=m,t.loadAnimation=F,t.setSpeed=B,t.setDirection=y,t.play=L,t.pause=a,t.stop=h,t.togglePause=u,t.searchAnimations=z,t.resize=Q,t.goToAndStop=o,t.destroy=v,t.freeze=lt,t.unfreeze=it,t.setVolume=X,t.mute=W,t.unmute=K,t.getRegisteredAnimations=T,t})(),yt=function(){this._cbs=[],this.name="",this.path="",this.isLoaded=!1,this.currentFrame=0,this.currentRawFrame=0,this.firstFrame=0,this.totalFrames=0,this.frameRate=0,this.frameMult=0,this.playSpeed=1,this.playDirection=1,this.playCount=0,this.animationData={},this.assets=[],this.isPaused=!0,this.autoplay=!1,this.loop=!0,this.renderer=null,this.animationID=$t(),this.assetsPath="",this.timeCompleted=0,this.segmentPos=0,this.isSubframeEnabled=ie,this.segments=[],this._idle=!0,this._completedLoop=!1,this.projectInterface=ye(),this.imagePreloader=new Ft,this.audioController=Dt(),this.markers=[],this.configAnimation=this.configAnimation.bind(this),this.onSetupError=this.onSetupError.bind(this),this.onSegmentComplete=this.onSegmentComplete.bind(this)};P([st],yt),yt.prototype.setParams=function(t){(t.wrapper||t.container)&&(this.wrapper=t.wrapper||t.container);var e="svg";switch(t.animType?e=t.animType:t.renderer&&(e=t.renderer),e){case"canvas":this.renderer=new CanvasRenderer(this,t.rendererSettings);break;case"svg":this.renderer=new ee(this,t.rendererSettings);break;default:this.renderer=new HybridRenderer(this,t.rendererSettings)}this.imagePreloader.setCacheType(e,this.renderer.globalData.defs),this.renderer.setProjectInterface(this.projectInterface),this.animType=e,t.loop===""||t.loop===null||t.loop===void 0||t.loop===!0?this.loop=!0:t.loop===!1?this.loop=!1:this.loop=parseInt(t.loop,10),this.autoplay="autoplay"in t?t.autoplay:!0,this.name=t.name?t.name:"",this.autoloadSegments=Object.prototype.hasOwnProperty.call(t,"autoloadSegments")?t.autoloadSegments:!0,this.assetsPath=t.assetsPath,this.initialSegment=t.initialSegment,t.audioFactory&&this.audioController.setAudioFactory(t.audioFactory),t.animationData?this.setupAnimation(t.animationData):t.path&&(t.path.lastIndexOf("\\")!==-1?this.path=t.path.substr(0,t.path.lastIndexOf("\\")+1):this.path=t.path.substr(0,t.path.lastIndexOf("/")+1),this.fileName=t.path.substr(t.path.lastIndexOf("/")+1),this.fileName=this.fileName.substr(0,this.fileName.lastIndexOf(".json")),k.loadAnimation(t.path,this.configAnimation,this.onSetupError))},yt.prototype.onSetupError=function(){this.trigger("data_failed")},yt.prototype.setupAnimation=function(t){k.completeAnimation(t,this.configAnimation)},yt.prototype.setData=function(t,e){e&&typeof e!="object"&&(e=JSON.parse(e));var n={wrapper:t,animationData:e},i=t.attributes;n.path=i.getNamedItem("data-animation-path")?i.getNamedItem("data-animation-path").value:i.getNamedItem("data-bm-path")?i.getNamedItem("data-bm-path").value:i.getNamedItem("bm-path")?i.getNamedItem("bm-path").value:"",n.animType=i.getNamedItem("data-anim-type")?i.getNamedItem("data-anim-type").value:i.getNamedItem("data-bm-type")?i.getNamedItem("data-bm-type").value:i.getNamedItem("bm-type")?i.getNamedItem("bm-type").value:i.getNamedItem("data-bm-renderer")?i.getNamedItem("data-bm-renderer").value:i.getNamedItem("bm-renderer")?i.getNamedItem("bm-renderer").value:"canvas";var s=i.getNamedItem("data-anim-loop")?i.getNamedItem("data-anim-loop").value:i.getNamedItem("data-bm-loop")?i.getNamedItem("data-bm-loop").value:i.getNamedItem("bm-loop")?i.getNamedItem("bm-loop").value:"";s==="false"?n.loop=!1:s==="true"?n.loop=!0:s!==""&&(n.loop=parseInt(s,10)),n.autoplay=(i.getNamedItem("data-anim-autoplay")?i.getNamedItem("data-anim-autoplay").value:i.getNamedItem("data-bm-autoplay")?i.getNamedItem("data-bm-autoplay").value:i.getNamedItem("bm-autoplay")?i.getNamedItem("bm-autoplay").value:!0)!=="false",n.name=i.getNamedItem("data-name")?i.getNamedItem("data-name").value:i.getNamedItem("data-bm-name")?i.getNamedItem("data-bm-name").value:i.getNamedItem("bm-name")?i.getNamedItem("bm-name").value:"",(i.getNamedItem("data-anim-prerender")?i.getNamedItem("data-anim-prerender").value:i.getNamedItem("data-bm-prerender")?i.getNamedItem("data-bm-prerender").value:i.getNamedItem("bm-prerender")?i.getNamedItem("bm-prerender").value:"")==="false"&&(n.prerender=!1),this.setParams(n)},yt.prototype.includeLayers=function(t){t.op>this.animationData.op&&(this.animationData.op=t.op,this.totalFrames=Math.floor(t.op-this.animationData.ip));var e=this.animationData.layers,n,i=e.length,s=t.layers,r,c=s.length;for(r=0;r<c;r+=1)for(n=0;n<i;){if(e[n].id===s[r].id){e[n]=s[r];break}n+=1}if((t.chars||t.fonts)&&(this.renderer.globalData.fontManager.addChars(t.chars),this.renderer.globalData.fontManager.addFonts(t.fonts,this.renderer.globalData.defs)),t.assets)for(i=t.assets.length,n=0;n<i;n+=1)this.animationData.assets.push(t.assets[n]);this.animationData.__complete=!1,k.completeAnimation(this.animationData,this.onSegmentComplete)},yt.prototype.onSegmentComplete=function(t){this.animationData=t,ue&&ue.initExpressions(this),this.loadNextSegment()},yt.prototype.loadNextSegment=function(){var t=this.animationData.segments;if(!t||t.length===0||!this.autoloadSegments){this.trigger("data_ready"),this.timeCompleted=this.totalFrames;return}var e=t.shift();this.timeCompleted=e.time*this.frameRate;var n=this.path+this.fileName+"_"+this.segmentPos+".json";this.segmentPos+=1,k.loadData(n,this.includeLayers.bind(this),function(){this.trigger("data_failed")}.bind(this))},yt.prototype.loadSegments=function(){this.animationData.segments||(this.timeCompleted=this.totalFrames),this.loadNextSegment()},yt.prototype.imagesLoaded=function(){this.trigger("loaded_images"),this.checkLoaded()},yt.prototype.preloadImages=function(){this.imagePreloader.setAssetsPath(this.assetsPath),this.imagePreloader.setPath(this.path),this.imagePreloader.loadAssets(this.animationData.assets,this.imagesLoaded.bind(this))},yt.prototype.configAnimation=function(t){if(this.renderer)try{this.animationData=t,this.initialSegment?(this.totalFrames=Math.floor(this.initialSegment[1]-this.initialSegment[0]),this.firstFrame=Math.round(this.initialSegment[0])):(this.totalFrames=Math.floor(this.animationData.op-this.animationData.ip),this.firstFrame=Math.round(this.animationData.ip)),this.renderer.configAnimation(t),t.assets||(t.assets=[]),this.assets=this.animationData.assets,this.frameRate=this.animationData.fr,this.frameMult=this.animationData.fr/1e3,this.renderer.searchExtraCompositions(t.assets),this.markers=an(t.markers||[]),this.trigger("config_ready"),this.preloadImages(),this.loadSegments(),this.updaFrameModifier(),this.waitForFontsLoaded(),this.isPaused&&this.audioController.pause()}catch(e){this.triggerConfigError(e)}},yt.prototype.waitForFontsLoaded=function(){this.renderer&&(this.renderer.globalData.fontManager.isLoaded?this.checkLoaded():setTimeout(this.waitForFontsLoaded.bind(this),20))},yt.prototype.checkLoaded=function(){!this.isLoaded&&this.renderer.globalData.fontManager.isLoaded&&(this.imagePreloader.loadedImages()||this.renderer.rendererType!=="canvas")&&this.imagePreloader.loadedFootages()&&(this.isLoaded=!0,ue&&ue.initExpressions(this),this.renderer.initItems(),setTimeout(function(){this.trigger("DOMLoaded")}.bind(this),0),this.gotoFrame(),this.autoplay&&this.play())},yt.prototype.resize=function(){this.renderer.updateContainerSize()},yt.prototype.setSubframe=function(t){this.isSubframeEnabled=!!t},yt.prototype.gotoFrame=function(){this.currentFrame=this.isSubframeEnabled?this.currentRawFrame:~~this.currentRawFrame,this.timeCompleted!==this.totalFrames&&this.currentFrame>this.timeCompleted&&(this.currentFrame=this.timeCompleted),this.trigger("enterFrame"),this.renderFrame(),this.trigger("drawnFrame")},yt.prototype.renderFrame=function(){if(!(this.isLoaded===!1||!this.renderer))try{this.renderer.renderFrame(this.currentFrame+this.firstFrame)}catch(t){this.triggerRenderFrameError(t)}},yt.prototype.play=function(t){t&&this.name!==t||this.isPaused===!0&&(this.isPaused=!1,this.audioController.resume(),this._idle&&(this._idle=!1,this.trigger("_active")))},yt.prototype.pause=function(t){t&&this.name!==t||this.isPaused===!1&&(this.isPaused=!0,this._idle=!0,this.trigger("_idle"),this.audioController.pause())},yt.prototype.togglePause=function(t){t&&this.name!==t||(this.isPaused===!0?this.play():this.pause())},yt.prototype.stop=function(t){t&&this.name!==t||(this.pause(),this.playCount=0,this._completedLoop=!1,this.setCurrentRawFrameValue(0))},yt.prototype.getMarkerData=function(t){for(var e,n=0;n<this.markers.length;n+=1)if(e=this.markers[n],e.payload&&e.payload.name===t)return e;return null},yt.prototype.goToAndStop=function(t,e,n){if(!(n&&this.name!==n)){var i=Number(t);if(isNaN(i)){var s=this.getMarkerData(t);s&&this.goToAndStop(s.time,!0)}else e?this.setCurrentRawFrameValue(t):this.setCurrentRawFrameValue(t*this.frameModifier);this.pause()}},yt.prototype.goToAndPlay=function(t,e,n){if(!(n&&this.name!==n)){var i=Number(t);if(isNaN(i)){var s=this.getMarkerData(t);s&&(s.duration?this.playSegments([s.time,s.time+s.duration],!0):this.goToAndStop(s.time,!0))}else this.goToAndStop(i,e,n);this.play()}},yt.prototype.advanceTime=function(t){if(!(this.isPaused===!0||this.isLoaded===!1)){var e=this.currentRawFrame+t*this.frameModifier,n=!1;e>=this.totalFrames-1&&this.frameModifier>0?!this.loop||this.playCount===this.loop?this.checkSegments(e>this.totalFrames?e%this.totalFrames:0)||(n=!0,e=this.totalFrames-1):e>=this.totalFrames?(this.playCount+=1,this.checkSegments(e%this.totalFrames)||(this.setCurrentRawFrameValue(e%this.totalFrames),this._completedLoop=!0,this.trigger("loopComplete"))):this.setCurrentRawFrameValue(e):e<0?this.checkSegments(e%this.totalFrames)||(this.loop&&!(this.playCount--<=0&&this.loop!==!0)?(this.setCurrentRawFrameValue(this.totalFrames+e%this.totalFrames),this._completedLoop?this.trigger("loopComplete"):this._completedLoop=!0):(n=!0,e=0)):this.setCurrentRawFrameValue(e),n&&(this.setCurrentRawFrameValue(e),this.pause(),this.trigger("complete"))}},yt.prototype.adjustSegment=function(t,e){this.playCount=0,t[1]<t[0]?(this.frameModifier>0&&(this.playSpeed<0?this.setSpeed(-this.playSpeed):this.setDirection(-1)),this.totalFrames=t[0]-t[1],this.timeCompleted=this.totalFrames,this.firstFrame=t[1],this.setCurrentRawFrameValue(this.totalFrames-.001-e)):t[1]>t[0]&&(this.frameModifier<0&&(this.playSpeed<0?this.setSpeed(-this.playSpeed):this.setDirection(1)),this.totalFrames=t[1]-t[0],this.timeCompleted=this.totalFrames,this.firstFrame=t[0],this.setCurrentRawFrameValue(.001+e)),this.trigger("segmentStart")},yt.prototype.setSegment=function(t,e){var n=-1;this.isPaused&&(this.currentRawFrame+this.firstFrame<t?n=t:this.currentRawFrame+this.firstFrame>e&&(n=e-t)),this.firstFrame=t,this.totalFrames=e-t,this.timeCompleted=this.totalFrames,n!==-1&&this.goToAndStop(n,!0)},yt.prototype.playSegments=function(t,e){if(e&&(this.segments.length=0),typeof t[0]=="object"){var n,i=t.length;for(n=0;n<i;n+=1)this.segments.push(t[n])}else this.segments.push(t);this.segments.length&&e&&this.adjustSegment(this.segments.shift(),0),this.isPaused&&this.play()},yt.prototype.resetSegments=function(t){this.segments.length=0,this.segments.push([this.animationData.ip,this.animationData.op]),t&&this.checkSegments(0)},yt.prototype.checkSegments=function(t){return this.segments.length?(this.adjustSegment(this.segments.shift(),t),!0):!1},yt.prototype.destroy=function(t){t&&this.name!==t||!this.renderer||(this.renderer.destroy(),this.imagePreloader.destroy(),this.trigger("destroy"),this._cbs=null,this.onEnterFrame=null,this.onLoopComplete=null,this.onComplete=null,this.onSegmentStart=null,this.onDestroy=null,this.renderer=null,this.renderer=null,this.imagePreloader=null,this.projectInterface=null)},yt.prototype.setCurrentRawFrameValue=function(t){this.currentRawFrame=t,this.gotoFrame()},yt.prototype.setSpeed=function(t){this.playSpeed=t,this.updaFrameModifier()},yt.prototype.setDirection=function(t){this.playDirection=t<0?-1:1,this.updaFrameModifier()},yt.prototype.setVolume=function(t,e){e&&this.name!==e||this.audioController.setVolume(t)},yt.prototype.getVolume=function(){return this.audioController.getVolume()},yt.prototype.mute=function(t){t&&this.name!==t||this.audioController.mute()},yt.prototype.unmute=function(t){t&&this.name!==t||this.audioController.unmute()},yt.prototype.updaFrameModifier=function(){this.frameModifier=this.frameMult*this.playSpeed*this.playDirection,this.audioController.setRate(this.playSpeed*this.playDirection)},yt.prototype.getPath=function(){return this.path},yt.prototype.getAssetsPath=function(t){var e="";if(t.e)e=t.p;else if(this.assetsPath){var n=t.p;n.indexOf("images/")!==-1&&(n=n.split("/")[1]),e=this.assetsPath+n}else e=this.path,e+=t.u?t.u:"",e+=t.p;return e},yt.prototype.getAssetData=function(t){for(var e=0,n=this.assets.length;e<n;){if(t===this.assets[e].id)return this.assets[e];e+=1}return null},yt.prototype.hide=function(){this.renderer.hide()},yt.prototype.show=function(){this.renderer.show()},yt.prototype.getDuration=function(t){return t?this.totalFrames:this.totalFrames/this.frameRate},yt.prototype.trigger=function(t){if(this._cbs&&this._cbs[t])switch(t){case"enterFrame":case"drawnFrame":this.triggerEvent(t,new We(t,this.currentFrame,this.totalFrames,this.frameModifier));break;case"loopComplete":this.triggerEvent(t,new Ge(t,this.loop,this.playCount,this.frameMult));break;case"complete":this.triggerEvent(t,new Se(t,this.frameMult));break;case"segmentStart":this.triggerEvent(t,new $e(t,this.firstFrame,this.totalFrames));break;case"destroy":this.triggerEvent(t,new ve(t,this));break;default:this.triggerEvent(t)}t==="enterFrame"&&this.onEnterFrame&&this.onEnterFrame.call(this,new We(t,this.currentFrame,this.totalFrames,this.frameMult)),t==="loopComplete"&&this.onLoopComplete&&this.onLoopComplete.call(this,new Ge(t,this.loop,this.playCount,this.frameMult)),t==="complete"&&this.onComplete&&this.onComplete.call(this,new Se(t,this.frameMult)),t==="segmentStart"&&this.onSegmentStart&&this.onSegmentStart.call(this,new $e(t,this.firstFrame,this.totalFrames)),t==="destroy"&&this.onDestroy&&this.onDestroy.call(this,new ve(t,this))},yt.prototype.triggerRenderFrameError=function(t){var e=new _e(t,this.currentFrame);this.triggerEvent("error",e),this.onError&&this.onError.call(this,e)},yt.prototype.triggerConfigError=function(t){var e=new Je(t,this.currentFrame);this.triggerEvent("error",e),this.onError&&this.onError.call(this,e)};function Mi(){this.effectElements=[]}var Rt={};function Si(t){At=t}function Dn(){fn===!0?Yt.searchAnimations(Hn,fn,Nn):Yt.searchAnimations()}function Li(t){ie=t}function Ei(t){Me=t}function Pi(t){return fn===!0&&(t.animationData=JSON.parse(Hn)),Yt.loadAnimation(t)}function Fi(t){if(typeof t=="string")switch(t){case"high":Ot=200;break;default:case"medium":Ot=50;break;case"low":Ot=10}else!isNaN(t)&&t>1&&(Ot=t);Ot>=50}function Ti(){return typeof navigator<"u"}function Ii(t,e){t==="expressions"&&(ue=e)}function zi(t){switch(t){case"propertyFactory":return q;case"shapePropertyFactory":return pt;case"matrix":return A;default:return null}}Rt.play=Yt.play,Rt.pause=Yt.pause,Rt.setLocationHref=Si,Rt.togglePause=Yt.togglePause,Rt.setSpeed=Yt.setSpeed,Rt.setDirection=Yt.setDirection,Rt.stop=Yt.stop,Rt.searchAnimations=Dn,Rt.registerAnimation=Yt.registerAnimation,Rt.loadAnimation=Pi,Rt.setSubframeRendering=Li,Rt.resize=Yt.resize,Rt.goToAndStop=Yt.goToAndStop,Rt.destroy=Yt.destroy,Rt.setQuality=Fi,Rt.inBrowser=Ti,Rt.installPlugin=Ii,Rt.freeze=Yt.freeze,Rt.unfreeze=Yt.unfreeze,Rt.setVolume=Yt.setVolume,Rt.mute=Yt.mute,Rt.unmute=Yt.unmute,Rt.getRegisteredAnimations=Yt.getRegisteredAnimations,Rt.useWebWorker=function(t){Et=t},Rt.setIDPrefix=Ei,Rt.__getFactory=zi,Rt.version="5.8.1";function Bi(){document.readyState==="complete"&&(clearInterval(Ri),Dn())}function Vi(t){for(var e=Zn.split("&"),n=0;n<e.length;n+=1){var i=e[n].split("=");if(decodeURIComponent(i[0])==t)return decodeURIComponent(i[1])}return null}var fn="__[STANDALONE]__",Hn="__[ANIMATIONDATA]__",Nn="",Zn;if(fn){var jn=document.getElementsByTagName("script");Zn=(jn[jn.length-1]||{src:""}).src.replace(/^[^\?]+\??/,""),Nn=Vi("renderer")}var Ri=setInterval(Bi,100);return Rt})})),Un=Pn(ji(),1),Xn=Pn(Wi(),1),or=Pn(Zi(),1);function Ae(J,ct){ct===void 0&&(ct={});var bt=ct.insertAt;if(J&&typeof document<"u"){var vt=document.head||document.getElementsByTagName("head")[0],Lt=document.createElement("style");Lt.type="text/css",bt==="top"&&vt.firstChild?vt.insertBefore(Lt,vt.firstChild):vt.appendChild(Lt),Lt.styleSheet?Lt.styleSheet.cssText=J:Lt.appendChild(document.createTextNode(J))}}var Yn=`.pera-wallet-modal-header {
  position: absolute;
  top: -44px;
  right: 0px;
  left: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.pera-wallet-modal-header--mobile {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  position: static;
}
.pera-wallet-modal-header--mobile .pera-wallet-modal-header__close-button {
  width: 24px;
  height: 24px;
  margin: 0;
  padding: 0;
  background: transparent;
  border: unset;
  box-shadow: unset;
}

.pera-wallet-modal-header__brand {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
  font-weight: 600;
  line-height: 24px;
  letter-spacing: -0.1px;
  color: #ffffff;
}

.pera-wallet-modal-header__brand-text {
  display: flex;
  align-items: center;
  gap: 6px;
}

.pera-wallet-modal-header__version-number {
  color: #9d9dae;
  font-size: 12px;
  font-weight: 400;
  line-height: 18px;
  letter-spacing: 0.01;
}

.pera-wallet-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: auto;
  height: 48px;
  padding: 14px;
  border: none;
  border-radius: 12px;
  outline: none;
  cursor: pointer;
  font-family: var(--pera-wallet-modal-font-family);
  font-size: 14px;
}

.pera-wallet-modal-header__close-button {
  width: 32px;
  height: 32px;
  margin: 0;
  padding: 0;
  background: rgba(44, 53, 89, 0.1);
  border-radius: 8px;
}

.pera-wallet-modal-header__close-button__close-icon {
  width: 20px;
  height: 20px;
}`;Ae(Yn);var Qn=document.createElement("template");Qn.innerHTML=`
  <div class="${Re()?"pera-wallet-modal-header pera-wallet-modal-header--mobile":"pera-wallet-modal-header pera-wallet-modal-header--desktop"}">
      ${Re()?"":`<div class="pera-wallet-modal-header__brand">
              <img src="data:image/svg+xml,%3csvg width='24' height='24' viewBox='0 0 24 24' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3crect width='24' height='24' rx='4.8' fill='%23FFEE55'/%3e%3cpath d='M13.0408 5.92462C13.413 7.46693 13.2872 8.8236 12.7597 8.95482C12.2322 9.08605 11.5028 7.94214 11.1306 6.39983C10.7583 4.85752 10.8842 3.50085 11.4117 3.36963C11.9391 3.2384 12.6685 4.38231 13.0408 5.92462Z' fill='black'/%3e%3cpath d='M19.1876 7.25063C18.3632 6.37689 16.7231 6.61371 15.5243 7.77959C14.3254 8.94547 14.0219 10.5989 14.8463 11.4727C15.6707 12.3464 17.3108 12.1096 18.5097 10.9437C19.7085 9.77781 20.012 8.12438 19.1876 7.25063Z' fill='black'/%3e%3cpath d='M12.6308 20.6297C13.1583 20.4985 13.2656 19.0651 12.8705 17.4281C12.4754 15.7911 11.7275 14.5705 11.2 14.7017C10.6725 14.8329 10.5652 16.2663 10.9603 17.9033C11.3554 19.5403 12.1033 20.7609 12.6308 20.6297Z' fill='black'/%3e%3cpath d='M7.25371 8.05056C8.77551 8.49933 9.8875 9.28664 9.73741 9.80906C9.58731 10.3315 8.23197 10.3912 6.71016 9.94242C5.18836 9.49364 4.07637 8.70633 4.22646 8.18391C4.37656 7.66149 5.7319 7.60178 7.25371 8.05056Z' fill='black'/%3e%3cpath d='M17.1309 13.9497C18.7461 14.4261 19.9338 15.2357 19.7837 15.7581C19.6336 16.2806 18.2025 16.3179 16.5873 15.8416C14.9721 15.3653 13.7844 14.5556 13.9345 14.0332C14.0846 13.5108 15.5157 13.4734 17.1309 13.9497Z' fill='black'/%3e%3cpath d='M8.96609 12.8536C8.5887 12.4624 7.35088 13.0318 6.20133 14.1253C5.05177 15.2188 4.42581 16.4225 4.80319 16.8137C5.18058 17.2048 6.4184 16.6355 7.56796 15.542C8.71751 14.4484 9.34347 13.2448 8.96609 12.8536Z' fill='black'/%3e%3c/svg%3e" />

              <div class="pera-wallet-modal-header__brand-text">
                <span>Pera Connect</span>

                <span class="pera-wallet-modal-header__version-number">v1.6.0</span>
              </div>
            </div>
            `} 

      <button
        id="pera-wallet-modal-header-close-button"
        class="pera-wallet-button pera-wallet-modal-header__close-button">
        <img
          class="pera-wallet-modal-header__close-button__close-icon"
          src="${Re()?"data:image/svg+xml,%3csvg width='24' height='24' viewBox='0 0 24 24' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath d='M18 6L12 12M12 12L6 18M12 12L18 18M12 12L6 6' stroke='%232C3559' stroke-width='2'/%3e%3c/svg%3e":"data:image/svg+xml,%3csvg width='24' height='24' viewBox='0 0 24 24' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath d='M18 6L12 12M12 12L6 18M12 12L18 18M12 12L6 6' stroke='white' stroke-width='2'/%3e%3c/svg%3e"}"
        />
      </button>
    </div>
`;var Gi=class extends HTMLElement{constructor(){if(super(),this.attachShadow({mode:"open"}),this.shadowRoot){const J=document.createElement("style");J.textContent=Yn,this.shadowRoot.append(Qn.content.cloneNode(!0),J),this.onClose()}}onClose(){var J;const ct=(J=this.shadowRoot)===null||J===void 0?void 0:J.getElementById("pera-wallet-modal-header-close-button"),bt=this.getAttribute("modal-id");ct&&bt==="pera-wallet-redirect-modal-wrapper"&&ct.addEventListener("click",()=>{_n("pera-wallet-redirect-modal-wrapper")})}},Kn="data:image/svg+xml,%3csvg fill='none' height='80' width='80' xmlns='http://www.w3.org/2000/svg'%3e%3cpath clip-rule='evenodd' d='M39.9 80V68.99h-9.8V80h-.2V68.99h-3.5a6.503 6.503 0 0 1-6.247-4.7 6.514 6.514 0 0 1-4.445-4.444 6.503 6.503 0 0 1-4.695-6.246v-3.5H0v-.2h11.013v-9.8H0v-.2h11.013v-9.8H0v-.2h11.013v-3.5a6.503 6.503 0 0 1 4.694-6.246 6.513 6.513 0 0 1 4.447-4.447 6.503 6.503 0 0 1 6.246-4.696h3.5V0h.2v11.011h9.8V0h.2v11.011h9.8V0h.2v11.011h3.5a6.503 6.503 0 0 1 6.247 4.697 6.514 6.514 0 0 1 4.443 4.444 6.503 6.503 0 0 1 4.701 6.248v3.5H80v.2H68.991v9.8H80v.2H68.991v9.8H80v.2H68.991v3.5a6.503 6.503 0 0 1-4.701 6.248 6.514 6.514 0 0 1-4.443 4.442 6.503 6.503 0 0 1-6.247 4.7h-3.5V80h-.2V68.99h-9.8V80zm28.89-40.1a28.728 28.728 0 0 0-1.746-9.8h-2.5v9.8h4.247zm-4.246.2h4.247a28.729 28.729 0 0 1-1.747 9.8h-2.5zm-.2-.2v-9.8H60.1v9.8zm-4.244.2h4.244v9.8H60.1zm-.2-.2a19.807 19.807 0 0 0-2.633-9.8H50.1v9.8zm-9.8.2h9.8a19.807 19.807 0 0 1-2.633 9.8H50.1zm-.2-.2v-9.8h-9.8v9.8zm-9.8.2h9.8v9.8h-9.8zm-.2-.2v-9.8h-9.8v9.8zm-9.8.2h9.8v9.8h-9.8zm-.2-.2v-9.8h-7.167a19.807 19.807 0 0 0-2.633 9.8zm-9.8.2h9.8v9.8h-7.167a19.807 19.807 0 0 1-2.633-9.8zm-.2-.2v-9.8h-4.245v9.8zm-4.245.2H19.9v9.8h-4.245zm-.2-.2v-9.8H12.96a28.726 28.726 0 0 0-1.748 9.8h4.242zm-4.242.2h4.242v9.8H12.96a28.726 28.726 0 0 1-1.748-9.8zm0 13.5v-3.5h1.608a28.876 28.876 0 0 0 2.634 5.327v2.617c0 .543.066 1.07.192 1.575a6.303 6.303 0 0 1-4.434-6.019zm4.242 1.449a28.674 28.674 0 0 1-2.42-4.949h2.42zm.2.32V50.1H19.9v9.8h-.702a28.915 28.915 0 0 1-3.543-4.53zM20.1 59.9v-9.8h2.518a20.2 20.2 0 0 0 7.282 7.282V59.9zm0-10h2.403a19.966 19.966 0 0 1-2.403-7.053zm9.8 7.25a20 20 0 0 1-7.05-7.05h7.05zm.2.117V50.1h9.8v9.8a19.807 19.807 0 0 1-9.8-2.633zm10 2.633v-9.8h9.8v7.167a19.807 19.807 0 0 1-9.8 2.633zm10-2.75V50.1h7.05a20 20 0 0 1-7.05 7.05zm0 .232a20.2 20.2 0 0 0 7.282-7.282H59.9v9.8h-9.8zm7.397-7.482H59.9v-7.053a19.966 19.966 0 0 1-2.403 7.053zm2.603 10v-9.8h4.244v5.28a28.91 28.91 0 0 1-3.538 4.52zm4.444-4.841V50.1h2.426a28.67 28.67 0 0 1-2.426 4.959zm0 .378a28.881 28.881 0 0 0 2.64-5.337h1.607v3.5a6.303 6.303 0 0 1-4.44 6.021 6.514 6.514 0 0 0 .193-1.577zm2.713-5.537h1.534v-6.477a28.817 28.817 0 0 1-1.534 6.477zm-56.044 0h1.535a28.807 28.807 0 0 1-1.535-6.477zm57.578-20v-3.5a6.303 6.303 0 0 0-4.44-6.02c.126.504.193 1.031.193 1.575v2.608a28.877 28.877 0 0 1 2.639 5.337zm-1.534.2h1.534v6.477a28.815 28.815 0 0 0-1.534-6.477zm-.288-.2a28.673 28.673 0 0 0-2.425-4.958V29.9zm-2.625 0v-5.279a28.911 28.911 0 0 0-3.538-4.521H60.1v9.8zm-4.444 0v-9.8h-9.8v2.518a20.2 20.2 0 0 1 7.282 7.282zm-2.403.2H59.9v7.053a19.966 19.966 0 0 0-2.403-7.053zm-.347-.2a20 20 0 0 0-7.05-7.05v7.05zm-7.25 0v-7.167a19.807 19.807 0 0 0-9.8-2.633v9.8zm-10 0v-9.8a19.807 19.807 0 0 0-9.8 2.633V29.9zm-10 0v-7.05a20 20 0 0 0-7.05 7.05zm-7.282 0a20.2 20.2 0 0 1 7.282-7.282V20.1h-9.8v9.8zm-2.518.2h2.403a19.966 19.966 0 0 0-2.403 7.053zm-.2-.2v-9.8h-.701a28.915 28.915 0 0 0-3.544 4.53v5.27zm-4.445 0v-4.948a28.665 28.665 0 0 0-2.42 4.948zm-2.634 0a28.874 28.874 0 0 1 2.634-5.327v-2.618c0-.543.066-1.07.191-1.574a6.303 6.303 0 0 0-4.433 6.019v3.5zm-1.608.2h1.535a28.81 28.81 0 0 0-1.535 6.477zM36.58 68.79H30.1v-1.536c2.06.749 4.23 1.27 6.479 1.535zm3.321-.001a28.726 28.726 0 0 1-9.8-1.748v-2.497h9.8zm-10-1.822v-2.423h-4.953a28.678 28.678 0 0 0 4.953 2.423zm10-2.623h-9.8V60.1h9.8zm-10 0V60.1h-9.8v.702a28.915 28.915 0 0 0 4.526 3.542H29.9zm7.254-4.444H30.1v-2.403a19.966 19.966 0 0 0 7.053 2.403zm0-39.8a19.966 19.966 0 0 0-7.054 2.403V20.1h7.053zm2.746-.2h-9.8v-4.245h9.8zm-10 0v-4.245h-5.27a28.907 28.907 0 0 0-4.53 3.544v.701zm10-4.445h-9.8V12.96a28.729 28.729 0 0 1 9.8-1.749zm-10 0v-2.421a28.668 28.668 0 0 0-4.95 2.42h4.95zm6.679-4.244a28.81 28.81 0 0 0-6.479 1.536V11.21h6.479zm-6.679 1.61v-1.61h-3.5a6.303 6.303 0 0 0-6.02 4.436 6.514 6.514 0 0 1 1.575-.192h2.617A28.877 28.877 0 0 1 29.9 12.82zm0 55.968V67.18a28.878 28.878 0 0 1-5.331-2.636h-2.614c-.543 0-1.07-.067-1.575-.192a6.303 6.303 0 0 0 6.02 4.437zm20.2 0h3.5a6.303 6.303 0 0 0 6.02-4.438 6.513 6.513 0 0 1-1.576.193h-2.608a28.879 28.879 0 0 1-5.336 2.638zm-.2-1.534v1.534h-6.475a28.808 28.808 0 0 0 6.475-1.534zm.2-.287a28.671 28.671 0 0 0 4.957-2.424H50.1v2.424zm-.2-2.424v2.499a28.728 28.728 0 0 1-9.8 1.746v-4.245zm.2-.2h5.278a28.914 28.914 0 0 0 4.522-3.538V60.1h-9.8zm-.2-4.244v4.244h-9.8V60.1zm0-2.603V59.9h-7.053a19.966 19.966 0 0 0 7.053-2.403zm0-37.397v2.403a19.966 19.966 0 0 0-7.053-2.403H49.9zm.2-.2h9.8v-.705a28.911 28.911 0 0 0-4.526-3.54H50.1V19.9zm-.2-4.245V19.9h-9.8v-4.245h9.8zm.2-.2h4.954a28.676 28.676 0 0 0-4.954-2.423zm-.2-2.497v2.497h-9.8V11.21a28.75 28.75 0 0 1 9.8 1.747zm.2-.14a28.877 28.877 0 0 1 5.332 2.637h2.612c.543 0 1.071.066 1.576.192a6.303 6.303 0 0 0-6.02-4.436h-3.5zm-.2-1.607v1.534a28.812 28.812 0 0 0-6.475-1.534H49.9zm-34.245 44.53v2.303c0 .567.075 1.117.215 1.64a6.309 6.309 0 0 0 1.643.216h1.41a29.118 29.118 0 0 1-3.268-4.16zm3.458 4.359h-1.6a6.513 6.513 0 0 1-1.578-.193 6.315 6.315 0 0 0 4.157 4.157 6.517 6.517 0 0 1-.192-1.575v-1.602a29.35 29.35 0 0 1-.787-.787zm.787.509a29.029 29.029 0 0 1-.508-.509h.508zm.2.469v1.411c0 .567.075 1.117.215 1.64.523.14 1.073.215 1.64.215h2.3a29.118 29.118 0 0 1-4.155-3.266zm35.649 3.266h2.295c.567 0 1.117-.075 1.64-.216a6.286 6.286 0 0 0 .216-1.639v-1.407a29.116 29.116 0 0 1-4.151 3.262zm4.35-3.454v1.598a6.53 6.53 0 0 1-.192 1.574 6.314 6.314 0 0 0 4.155-4.154 6.509 6.509 0 0 1-1.572.191h-1.6a29.08 29.08 0 0 1-.791.791zm.982-.991h1.41c.565 0 1.114-.075 1.636-.215a6.31 6.31 0 0 0 .216-1.641V55.75a29.113 29.113 0 0 1-3.262 4.15zm3.262-35.65v-2.295c0-.568-.075-1.117-.216-1.64a6.307 6.307 0 0 0-1.637-.215h-1.41a29.112 29.112 0 0 1 3.263 4.15zM60.89 19.9h1.6c.542 0 1.069.066 1.573.192a6.314 6.314 0 0 0-4.156-4.157 6.51 6.51 0 0 1 .192 1.576v1.598c.269.259.532.522.79.791zm-.991-.981V17.51a6.31 6.31 0 0 0-.216-1.64 6.308 6.308 0 0 0-1.64-.216h-2.299a29.108 29.108 0 0 1 4.155 3.264zm-35.641-3.264h-2.304a6.31 6.31 0 0 0-1.639.215 6.306 6.306 0 0 0-.216 1.641v1.412a29.115 29.115 0 0 1 4.159-3.268zM19.9 19.113v-1.602c0-.543.067-1.072.193-1.577a6.315 6.315 0 0 0-4.159 4.16 6.518 6.518 0 0 1 1.58-.194h1.6c.257-.267.519-.53.786-.787zm-.508.787h.508v-.508c-.171.167-.34.337-.508.508zm-.47.2h-1.409a6.31 6.31 0 0 0-1.643.216 6.308 6.308 0 0 0-.215 1.639v2.305a29.107 29.107 0 0 1 3.268-4.16zm41.178-.712c.173.168.344.34.512.512H60.1zm.513 40.712c-.169.173-.34.344-.513.513V60.1z' fill='%2394a3b8' fill-rule='evenodd'/%3e%3crect fill='black' height='80' rx='16' width='80'/%3e%3cpath d='M43.47 19.752c1.24 5.14.821 9.663-.937 10.1-1.758.438-4.19-3.375-5.43-8.517-1.241-5.14-.822-9.663.936-10.1 1.759-.438 4.19 3.376 5.43 8.517zm20.49 4.42c-2.749-2.913-8.216-2.123-12.212 1.763s-5.008 9.398-2.26 12.31 8.215 2.123 12.211-1.763 5.008-9.398 2.26-12.31zM42.102 68.769c1.758-.438 2.116-5.216.8-10.673-1.318-5.456-3.81-9.525-5.57-9.088-1.757.438-2.115 5.216-.798 10.672 1.317 5.457 3.81 9.526 5.568 9.089zM24.18 26.838c5.073 1.496 8.78 4.12 8.28 5.862-.5 1.741-5.019 1.94-10.091.444-5.073-1.496-8.78-4.12-8.28-5.861.501-1.742 5.019-1.941 10.092-.445zm32.924 19.664c5.384 1.588 9.343 4.286 8.843 6.028-.5 1.741-5.27 1.866-10.654.278-5.385-1.588-9.343-4.286-8.843-6.028.5-1.741 5.27-1.866 10.654-.278zm-27.216-3.654c-1.258-1.304-5.384.594-9.215 4.24-3.832 3.644-5.919 7.656-4.66 8.96 1.257 1.304 5.383-.594 9.215-4.239s5.918-7.657 4.66-8.96z' fill='%23fe5'/%3e%3c/svg%3e",Jn=`.pera-wallet-download-qr-code-wrapper {
  display: flex;
  align-items: center;
  justify-content: center;
  width: fit-content;
  margin: 26px auto 0;
  padding: 10px;
  box-shadow: 0px 20px 60px rgba(26, 35, 91, 0.15), 0px 4px 12px rgba(26, 35, 91, 0.05), 0px 1px 4px rgba(26, 35, 91, 0.06);
  border-radius: 24px;
}

@media (max-width: 767px) {
  .pera-wallet-download-qr-code-wrapper {
    margin-top: 51px;
  }
}`;Ae(Jn);var ti=document.createElement("template");ti.innerHTML=`
  <div id="pera-wallet-download-qr-code-wrapper" class="pera-wallet-download-qr-code-wrapper"></div>  
`;var $i=class extends HTMLElement{constructor(){if(super(),this.attachShadow({mode:"open"}),this.shadowRoot){const J=document.createElement("style");J.textContent=Jn,this.shadowRoot.append(ti.content.cloneNode(!0),J)}}connectedCallback(){var J;const ct=new Un.default({width:205,height:205,type:"svg",data:Oi,image:Kn,dotsOptions:{color:"#000",type:"extra-rounded"},imageOptions:{crossOrigin:"anonymous",margin:10},cornersSquareOptions:{type:"extra-rounded"},cornersDotOptions:{type:"dot"}}),bt=(J=this.shadowRoot)===null||J===void 0?void 0:J.getElementById("pera-wallet-download-qr-code-wrapper");bt&&ct.append(bt)}},kn="data:image/svg+xml,%3csvg width='24' height='24' viewBox='0 0 24 24' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath d='M8.5 19L15.5 12L8.5 5' stroke='%233C3C49' stroke-width='2'/%3e%3c/svg%3e",Fn="data:image/svg+xml,%3csvg width='32' height='35' viewBox='0 0 32 35' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath d='M18.2837 5.09271C19.0234 8.12325 18.7827 10.7913 17.7463 11.0519C16.7098 11.3126 15.27 9.06712 14.5304 6.03657C13.7908 3.00603 14.0315 0.337996 15.0679 0.0773547C16.1044 -0.183287 17.5441 2.06216 18.2837 5.09271Z' fill='%233C3C49'/%3e%3cpath d='M30.376 7.66915C28.7507 5.95537 25.5271 6.42918 23.1759 8.72745C20.8247 11.0257 20.2361 14.2781 21.8614 15.9919C23.4866 17.7057 26.7102 17.2319 29.0614 14.9336C31.4127 12.6354 32.0012 9.38294 30.376 7.66915Z' fill='%233C3C49'/%3e%3cpath d='M17.5511 34.0071C18.5876 33.7465 18.7914 30.9276 18.0064 27.711C17.2214 24.4945 15.7448 22.0982 14.7084 22.3589C13.6719 22.6195 13.4681 25.4383 14.2531 28.6549C15.0381 31.8715 16.5147 34.2677 17.5511 34.0071Z' fill='%233C3C49'/%3e%3cpath d='M6.91617 9.3015C9.9105 10.1763 12.1008 11.7187 11.8083 12.7466C11.5158 13.7745 8.85126 13.8986 5.85693 13.0239C2.8626 12.1491 0.672334 10.6067 0.964835 9.57881C1.25734 8.5509 3.92184 8.42674 6.91617 9.3015Z' fill='%233C3C49'/%3e%3cpath d='M26.3656 20.8508C29.5437 21.7793 31.883 23.3652 31.5905 24.3932C31.298 25.4211 28.4845 25.5017 25.3063 24.5732C22.1282 23.6448 19.7889 22.0588 20.0814 21.0309C20.3739 20.003 23.1874 19.9224 26.3656 20.8508Z' fill='%233C3C49'/%3e%3cpath d='M10.3069 18.7365C9.56299 17.9692 7.13209 19.0948 4.87736 21.2506C2.62264 23.4064 1.39791 25.776 2.14185 26.5432C2.8858 27.3105 5.3167 26.1849 7.57143 24.0291C9.82615 21.8733 11.0509 19.5037 10.3069 18.7365Z' fill='%233C3C49'/%3e%3c/svg%3e",An="data:image/svg+xml,%3csvg width='20' height='20' viewBox='0 0 20 20' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath fill-rule='evenodd' clip-rule='evenodd' d='M13.0892 9.41009C13.4147 9.73553 13.4147 10.2632 13.0892 10.5886L8.08924 15.5886C7.7638 15.914 7.23616 15.914 6.91072 15.5886C6.58529 15.2632 6.58529 14.7355 6.91072 14.4101L11.3215 9.99935L6.91073 5.5886C6.58529 5.26317 6.58529 4.73553 6.91073 4.41009C7.23616 4.08466 7.7638 4.08466 8.08924 4.41009L13.0892 9.41009Z' fill='white'/%3e%3c/svg%3e",ei=`.pera-wallet-connect-modal-desktop-mode {
  display: grid;
  grid-template-columns: 205px auto;
  gap: 70px;
}
.pera-wallet-connect-modal-desktop-mode--default .pera-wallet-connect-modal-desktop-mode__default-view {
  display: block;
}
.pera-wallet-connect-modal-desktop-mode--default .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-accordion-item--active .pera-wallet-accordion-item__content {
  height: 364px;
}
.pera-wallet-connect-modal-desktop-mode--default .pera-wallet-connect-modal-desktop-mode__default-view--web-wallet-not-avaliable .pera-wallet-accordion-item--web-wallet {
  display: none;
}
.pera-wallet-connect-modal-desktop-mode--default .pera-wallet-connect-modal-desktop-mode__default-view--web-wallet-not-avaliable .pera-wallet-accordion-item .pera-wallet-accordion-toggle {
  padding: 26px 24px 12px;
  border-radius: 24px 24px 0 0;
  transition: all ease-in 0.2s;
}
.pera-wallet-connect-modal-desktop-mode--default .pera-wallet-connect-modal-desktop-mode__default-view--web-wallet-not-avaliable .pera-wallet-accordion-item .pera-wallet-accordion-item__content {
  height: 434px;
  border-radius: 0 0 24px 24px;
  transition: height ease-in 0.2s;
}
.pera-wallet-connect-modal-desktop-mode--default .pera-wallet-connect-modal-desktop-mode__default-view--web-wallet-not-avaliable .pera-wallet-accordion-item .pera-wallet-accordion-icon {
  transform: rotate(90deg);
}
.pera-wallet-connect-modal-desktop-mode--default .pera-wallet-connect-modal-desktop-mode__default-view--web-wallet-not-avaliable .pera-wallet-connect-modal-desktop-mode__download-pera-description {
  margin-top: 50px;
}
.pera-wallet-connect-modal-desktop-mode--default .pera-wallet-connect-modal-desktop-mode__download-view {
  display: none;
}
.pera-wallet-connect-modal-desktop-mode--download .pera-wallet-connect-modal-desktop-mode__default-view {
  display: none;
}
.pera-wallet-connect-modal-desktop-mode--download .pera-wallet-connect-modal-desktop-mode__download-view {
  display: block;
}
.pera-wallet-connect-modal-desktop-mode--download .pera-wallet-connect-modal-desktop-mode__download-view .pera-wallet-connect-modal-download-pera-view__footer a {
  display: flex;
  cursor: pointer;
}
.pera-wallet-connect-modal-desktop-mode--compact {
  grid-template-columns: unset;
  gap: unset;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__web-wallet {
  padding: 28px 40px;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__web-wallet .pera-wallet-connect-modal-desktop-mode__web-wallet__logo-wrapper {
  box-shadow: unset;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__web-wallet .pera-wallet-connect-modal-desktop-mode__web-wallet__description {
  margin-bottom: 16px;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__web-wallet .pera-wallet-connect-modal-desktop-mode__web-wallet__launch-button {
  width: 172px;
  height: 40px;
  margin: 0 auto;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__web-wallet-iframe {
  height: 100%;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view {
  overflow: hidden;
  border-radius: 24px;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-accordion-item {
  margin-bottom: 0;
  border-radius: 0;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-accordion-item:not(:last-child) {
  border-bottom: 1px solid #e6e8ee;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-accordion-item #pera-wallet-iframe {
  height: 100%;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-accordion-toggle {
  padding: 20px;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-accordion-toggle__text, .pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-accordion-toggle__content-with-label__text {
  color: #626268;
  font-size: 14px;
  font-weight: 500;
  line-height: 24px;
  letter-spacing: -0.09px;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-accordion-toggle__bold-color {
  font-weight: 600;
  color: #1a1a1a;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-accordion-item--active .pera-wallet-accordion-item__content {
  height: 265px;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-connect-modal-desktop-mode__download-pera-container {
  display: flex;
  justify-content: space-between;
  margin-top: 14px;
  padding: 0 20px;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-connect-modal-desktop-mode__download-pera-description,
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-connect-modal-desktop-mode__download-pera-button {
  margin: 0;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-connect-modal-desktop-mode__download-pera-button {
  font-weight: 500;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-connect-qr-code-wrapper {
  margin: 4px auto 0;
  padding: 0;
  box-shadow: unset;
}
.pera-wallet-connect-modal-desktop-mode--compact .pera-wallet-connect-modal-desktop-mode__default-view .pera-wallet-connect-qr-code-wrapper svg {
  padding: 8px;
  box-shadow: 0px 20px 60px rgba(26, 35, 91, 0.15), 0px 4px 12px rgba(26, 35, 91, 0.05), 0px 1px 4px rgba(26, 35, 91, 0.06);
  border-radius: 12px;
}
.pera-wallet-connect-modal-desktop-mode--select-account {
  width: 100%;
  height: 100%;
}
.pera-wallet-connect-modal-desktop-mode--select-account.pera-wallet-connect-modal-desktop-mode--default {
  overflow: hidden;
}
.pera-wallet-connect-modal-desktop-mode--select-account .pera-wallet-connect-modal-desktop-mode__web-wallet-iframe {
  position: unset;
}
.pera-wallet-connect-modal-desktop-mode--select-account .pera-wallet-accordion {
  overflow: hidden;
}
.pera-wallet-connect-modal-desktop-mode--select-account #pera-wallet-iframe {
  position: absolute;
  top: 0;
  left: 0;
  z-index: 3;
  width: 100%;
  height: 100%;
  border-radius: 16px;
}

.pera-wallet-connect-modal-desktop-mode__accordion__description,
.pera-wallet-connect-modal-desktop-mode__connect-button-wrapper {
  padding: 0 40px 20px 64px;
}

.pera-wallet-connect-modal-desktop-mode__web-wallet {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  height: calc(100% - 88px);
  padding: 48px 52px 40px;
  margin: 0 auto;
}

.pera-wallet-connect-modal-desktop-mode__web-wallet__logo-wrapper {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 72px;
  height: 72px;
  margin: 0 auto 16px;
  background: #ffffff;
  border-radius: 50%;
  box-shadow: 0px 0px 1px rgba(12, 26, 75, 0.1), 0px 10px 16px rgba(20, 37, 63, 0.06);
}

.pera-wallet-connect-modal-desktop-mode__web-wallet__description {
  margin: 0 auto 32px;
  font-size: 14px;
  line-height: 24px;
  letter-spacing: -0.1px;
  text-align: center;
  color: #6a6a81;
}

.pera-wallet-connect-modal-desktop-mode__web-wallet__launch-button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  width: 100%;
  padding: 14px 0;
  color: #ffffff;
  background-color: #6b46fe;
  border-radius: 12px;
  font-size: 14px;
  font-weight: 500;
  line-height: 20px;
  letter-spacing: -0.1;
  border: none;
  outline: none;
  text-decoration: none;
  cursor: pointer;
}

.pera-wallet-connect-modal-desktop-mode__web-wallet-iframe {
  position: relative;
  width: fit-content;
  margin: 0 auto;
}

.pera-wallet-connect-modal-desktop-mode__connect-button {
  display: block;
  width: 100%;
  height: 48px;
  border: unset;
  border-radius: 6px;
  background-color: #333333;
  color: white;
  cursor: pointer;
  font-family: var(--pera-wallet-modal-font-family);
  font-size: 13px;
}

.pera-wallet-connect-qr-code-wrapper {
  width: fit-content;
  margin: 24px auto 0;
  padding: 10px;
  box-shadow: 0px 20px 60px rgba(26, 35, 91, 0.15), 0px 4px 12px rgba(26, 35, 91, 0.05), 0px 1px 4px rgba(26, 35, 91, 0.06);
  border-radius: 24px;
}

.pera-wallet-connect-modal-desktop-mode__download-pera-description {
  color: #838aa6;
  text-align: center;
  margin: 32px 0 12px;
  font-size: 13px;
  font-weight: 500;
  line-height: 20px;
  letter-spacing: -0.04px;
}

.pera-wallet-connect-modal-desktop-mode__download-pera-button {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 auto;
  padding: 0;
  color: #6b46fe;
  background-color: transparent;
  outline: none;
  border: none;
  font-weight: 600;
  font-size: 13px;
  line-height: 20px;
  letter-spacing: 0.01px;
  cursor: pointer;
}

.pera-wallet-connect-modal-download-pera-view__back-button {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 14px;
  padding: 12px 24px;
  color: #3c3c49;
  background-color: #ffffff;
  outline: none;
  box-shadow: 0px 0px 1px rgba(12, 26, 75, 0.24), 0px 3px 8px -1px rgba(50, 50, 71, 0.05);
  border: unset;
  border-radius: 24px;
  font-size: 14px;
  font-weight: 600;
  line-height: 24px;
  letter-spacing: -0.1px;
  cursor: pointer;
}

.pera-wallet-connect-modal-download-pera-view {
  padding: 32px 37px 28px;
  background-color: #ffffff;
  box-shadow: 0px 0px 1px rgba(12, 26, 75, 0.24), 0px 3px 8px -1px rgba(50, 50, 71, 0.05);
  border-radius: 24px;
}

.pera-wallet-connect-modal-download-pera-view__title {
  margin-bottom: 8px;
  color: #3c3c49;
  font-weight: 600;
  font-size: 15px;
  line-height: 18px;
  text-align: center;
  letter-spacing: -0.13px;
}

.pera-wallet-connect-modal-download-pera-view__footer {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  margin-top: 53px;
}

.pera-wallet-connect-modal-download-pera-view__footer__button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 8px 16px;
  color: #6a6a81;
  background-color: #ffffff;
  box-shadow: 0px 0px 1px rgba(12, 26, 75, 0.24), 0px 3px 8px -1px rgba(50, 50, 71, 0.05);
  text-decoration: none;
  border-radius: 12px;
  font-weight: 500;
  font-size: 13px;
  line-height: 200%;
  letter-spacing: -0.04px;
  cursor: pointer;
}

#pera-wallet-iframe {
  width: 285px;
  height: 376px;
  margin: 0 auto;
  border: none;
}

@media (max-width: 767px) {
  .pera-wallet-connect-modal-desktop-mode {
    grid-template-columns: 1fr;
    gap: 24px;
  }
  .pera-wallet-connect-qr-code-wrapper {
    margin-top: 16px;
  }
  .pera-wallet-connect-modal-download-pera-view {
    padding: 24px;
  }
  .pera-wallet-download-qr-code-wrapper {
    margin-top: 32px;
  }
  .pera-wallet-connect-modal-download-pera-view__footer {
    margin-top: 40px;
  }
}`;Ae(ei);var ni=`.pera-wallet-accordion-item {
  background-color: #ffffff;
  border-radius: 24px;
  box-shadow: 0px 1px 4px rgba(0, 0, 0, 0.02), 0px 4px 12px rgba(0, 0, 0, 0.03);
}
.pera-wallet-accordion-item:not(:last-of-type) {
  margin-bottom: 20px;
}
.pera-wallet-accordion-item:not(:last-of-type) .pera-wallet-accordion-panel {
  display: flex;
  align-items: center;
  justify-content: center;
}
.pera-wallet-accordion-item .pera-wallet-accordion-item__content {
  height: 0;
  overflow: hidden;
  color: #69708d;
  background-color: #ffffff;
  font-size: 13px;
  font-weight: 500;
  line-height: 20px;
  letter-spacing: -0.04px;
  transition: height ease-in 0.2s;
}
.pera-wallet-accordion-item--active .pera-wallet-accordion-toggle {
  padding: 26px 24px 12px;
  border-radius: 24px 24px 0 0;
  transition: all ease-in 0.2s;
}
.pera-wallet-accordion-item--active .pera-wallet-accordion-item__content {
  border-radius: 0 0 24px 24px;
  transition: height ease-in 0.2s;
}
.pera-wallet-accordion-item--active .pera-wallet-accordion-icon {
  transform: rotate(90deg);
}

.pera-wallet-accordion-toggle {
  position: relative;
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 24px;
  color: #2c3559;
  background-color: #ffffff;
  border: none;
  border-radius: 24px;
  outline: none;
  cursor: pointer;
  font-size: 16px;
  line-height: 18px;
  letter-spacing: -0.1px;
  font-weight: 600;
  transition: all ease-in 0.2s;
}
.pera-wallet-accordion-toggle__text, .pera-wallet-accordion-toggle__content-with-label__text {
  color: #626268;
}

.pera-wallet-accordion-icon {
  transition: all ease-in 0.2s;
}

.pera-wallet-accordion-toggle__bold-color {
  color: #1A1A1A;
  font-weight: 600;
}

.pera-wallet-accordion-toggle__content-with-label {
  display: flex;
  align-items: center;
  gap: 12px;
}

.pera-wallet-accordion-toggle__label {
  padding: 4px 9px;
  color: #1C786C;
  background: #E0FAEE;
  border-radius: 12px;
  font-size: 11px;
  font-weight: 600;
  line-height: 18px;
  letter-spacing: 0.01px;
}

.pera-wallet-accordion-toggle__button {
  position: absolute;
  z-index: 2;
  width: 100%;
  height: 100%;
  background: transparent;
  box-shadow: none;
  outline: none;
  border: none;
  cursor: pointer;
}

@media (max-width: 767px) {
  .pera-wallet-accordion-toggle {
    font-size: 14px;
    font-weight: 500;
    line-height: 24px;
    letter-spacing: -0.1px;
  }
}`;Ae(ni);var ii=document.createElement("template"),ri=document.createElement("style"),ai=document.createElement("style");ri.textContent=ei,ai.textContent=ni;ii.innerHTML=`
  <div id="pera-wallet-connect-modal-desktop-mode" class="pera-wallet-connect-modal-desktop-mode pera-wallet-connect-modal-desktop-mode--default">
      <pera-wallet-connect-modal-information-section></pera-wallet-connect-modal-information-section>

      <div class="pera-wallet-connect-modal-desktop-mode__default-view"></div>
       

      <div class="pera-wallet-connect-modal-desktop-mode__download-view">
        <button
          id="pera-wallet-connect-modal-download-pera-view-back-button"
          class="pera-wallet-connect-modal-download-pera-view__back-button">
          <img
            src="data:image/svg+xml,%3csvg width='24' height='24' viewBox='0 0 24 24' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath fill-rule='evenodd' clip-rule='evenodd' d='M10.7071 6.29387C11.0976 6.68439 11.0976 7.31756 10.7071 7.70808L7.41421 11.001L19 11.001C19.5523 11.001 20 11.4487 20 12.001C20 12.5533 19.5523 13.001 19 13.001L7.41421 13.001L10.7071 16.2939C11.0976 16.6844 11.0976 17.3176 10.7071 17.7081C10.3166 18.0986 9.68342 18.0986 9.29289 17.7081L4.29289 12.7081C4.10536 12.5205 4 12.2662 4 12.001C4 11.7358 4.10536 11.4814 4.29289 11.2939L9.29289 6.29387C9.68342 5.90335 10.3166 5.90335 10.7071 6.29387Z' fill='%233C3C49'/%3e%3c/svg%3e"
            alt="Back Arrow"
          />

          Back
        </button>

        <div class="pera-wallet-connect-modal-download-pera-view">
          <h1 class="pera-wallet-connect-modal-download-pera-view__title">
            Download Pera Wallet
          </h1>

          <pera-wallet-download-qr-code></pera-wallet-download-qr-code>

          <div class="pera-wallet-connect-modal-download-pera-view__footer">
            <a
              href="https://apps.apple.com/us/app/algorand-wallet/id1459898525"
              target="_blank"
              rel="noopener noreferrer">
              <img src="data:image/svg+xml,%3csvg width='40' height='40' viewBox='0 0 40 40' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3crect width='40' height='40' rx='12' fill='black'/%3e%3cpath d='M25.6308 20.3011C25.6416 19.4664 25.8633 18.6481 26.2753 17.9221C26.6873 17.1962 27.2763 16.5863 27.9873 16.1491C27.5356 15.5039 26.9397 14.973 26.2469 14.5984C25.554 14.2239 24.7834 14.016 23.9963 13.9914C22.317 13.8151 20.6891 14.9962 19.8333 14.9962C18.9611 14.9962 17.6436 14.0089 16.2249 14.0381C15.3072 14.0677 14.4128 14.3346 13.6289 14.8126C12.8451 15.2906 12.1984 15.9636 11.7519 16.7659C9.81789 20.1144 11.2605 25.0354 13.1132 27.742C14.0401 29.0674 15.1233 30.5478 16.5408 30.4953C17.9278 30.4378 18.4458 29.6108 20.1202 29.6108C21.779 29.6108 22.265 30.4953 23.7112 30.4619C25.1995 30.4378 26.1372 29.1307 27.0316 27.7928C27.6976 26.8484 28.2101 25.8047 28.55 24.7003C27.6853 24.3345 26.9474 23.7224 26.4283 22.9401C25.9092 22.1578 25.6318 21.2399 25.6308 20.3011ZM22.8993 12.2113C23.7108 11.2371 24.1106 9.98492 24.0138 8.7207C22.7739 8.85092 21.6287 9.44347 20.8062 10.3803C20.404 10.838 20.096 11.3704 19.8998 11.9472C19.7035 12.5239 19.6229 13.1337 19.6625 13.7417C20.2826 13.7481 20.8961 13.6137 21.4568 13.3486C22.0175 13.0835 22.5107 12.6946 22.8993 12.2113Z' fill='white'/%3e%3c/svg%3e" alt="App Store icon" />
            </a>

            <a
              href="https://play.google.com/store/apps/details?id=com.algorand.android"
              target="_blank"
              rel="noopener noreferrer">
              <img src="data:image/svg+xml,%3csvg width='40' height='40' viewBox='0 0 40 40' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3crect width='40' height='40' rx='12' fill='black'/%3e%3cpath d='M12.41 9.7719C12.1334 10.0219 11.9683 10.4388 11.9683 10.9922V10.8671V29.1294V29.0091C11.9683 29.5202 12.1099 29.9149 12.3497 30.169L12.4109 30.2277V30.228C12.6051 30.4035 12.854 30.4966 13.1393 30.4963C13.418 30.4963 13.7316 30.4073 14.0626 30.2194L26.0264 23.4107L30.1359 21.0717C30.6578 20.7748 30.9508 20.3917 30.9998 20.0014V19.9998C30.9508 19.6087 30.6578 19.2259 30.1359 18.9289L26.0261 16.5902L14.0627 9.78154C13.731 9.59325 13.4171 9.50391 13.1376 9.50391C12.8527 9.50391 12.6041 9.59677 12.41 9.7719H12.41Z' fill='%2300C1FF'/%3e%3cpath d='M12.411 30.2285L12.3497 30.1698C12.1099 29.9157 11.9683 29.5209 11.9683 29.0098V29.1301V10.8724V10.993C11.9683 10.4396 12.1334 10.0226 12.41 9.77268L22.622 20.0009L12.411 30.2285Z' fill='url(%23paint0_linear_173_14441)'/%3e%3cpath d='M26.0256 23.4102L22.6211 19.9996L26.0253 16.5896L30.1351 18.9283C30.657 19.2253 30.95 19.6081 30.9989 19.9993V20.0008C30.95 20.3911 30.657 20.7742 30.1351 21.0712L26.0256 23.4101' fill='url(%23paint1_linear_173_14441)'/%3e%3cpath d='M13.1374 30.4961C12.8522 30.4964 12.6033 30.4032 12.4092 30.2277V30.2275L22.6202 19.9999L26.0246 23.4104L14.0608 30.2191C13.7298 30.4071 13.4162 30.4961 13.1374 30.4961Z' fill='url(%23paint2_linear_173_14441)'/%3e%3cpath d='M22.6212 20.002L12.4092 9.7737C12.6033 9.59858 12.8519 9.50571 13.1368 9.50571C13.4163 9.50571 13.7302 9.59501 14.0618 9.78335L26.0253 16.592L22.6212 20.002' fill='url(%23paint3_linear_173_14441)'/%3e%3cpath d='M13.1394 30.6172C12.8542 30.6172 12.6049 30.524 12.4108 30.3486L12.4105 30.3489C12.4097 30.3481 12.4088 30.3473 12.4079 30.3466L12.3548 30.2947C12.3531 30.2931 12.3516 30.2912 12.3496 30.2893L12.4108 30.2279C12.6049 30.4034 12.8538 30.4966 13.1392 30.4962C13.4179 30.4962 13.7315 30.4073 14.0625 30.2193L26.0263 23.4106L26.1029 23.4874L26.0253 23.5316L14.0625 30.3398C13.7608 30.5111 13.4739 30.6004 13.2147 30.6153C13.1896 30.6165 13.1645 30.6171 13.1394 30.6172' fill='url(%23paint4_linear_173_14441)'/%3e%3cpath d='M12.3497 30.2891C12.1099 30.0349 11.9683 29.6406 11.9683 29.1292V29.0089C11.9683 29.52 12.1099 29.9146 12.3497 30.1688L12.4109 30.2275L12.3497 30.2891Z' fill='url(%23paint5_linear_173_14441)'/%3e%3cpath d='M26.1025 23.4882L26.0259 23.4114L30.1349 21.0727C30.6568 20.7758 30.9498 20.3927 30.9987 20.0025C30.9987 20.1457 30.9668 20.2889 30.9035 20.4282C30.7756 20.7091 30.5194 20.9744 30.135 21.1934L26.1025 23.4883' fill='url(%23paint6_linear_173_14441)'/%3e%3cpath d='M30.9991 20C30.9501 19.6089 30.6571 19.2261 30.1353 18.9291L26.0259 16.5907L26.1025 16.5139H26.1029L30.1353 18.8088C30.7106 19.1365 30.9987 19.5682 30.9991 20Z' fill='url(%23paint7_linear_173_14441)'/%3e%3cpath d='M11.9683 10.9922V10.8661C11.9683 10.8206 11.9695 10.7761 11.9718 10.7329V10.7309C11.9718 10.7303 11.9718 10.7297 11.972 10.729V10.7242C11.9969 10.284 12.1334 9.94066 12.3497 9.71139L12.4099 9.77198C12.1334 10.0219 11.9683 10.4388 11.9683 10.9922Z' fill='url(%23paint8_linear_173_14441)'/%3e%3cpath d='M26.026 16.5898L14.0625 9.78115C13.7308 9.59285 13.417 9.50355 13.1375 9.50355C12.8525 9.50355 12.6039 9.59642 12.4099 9.77154L12.3496 9.71091C12.3684 9.69096 12.388 9.67172 12.4082 9.65322C12.4089 9.65255 12.4099 9.65188 12.4105 9.65125C12.6031 9.47747 12.849 9.3846 13.1314 9.38293H13.1375C13.417 9.38293 13.7308 9.47227 14.0625 9.66064L26.1029 16.5128L26.1026 16.513L26.026 16.5898Z' fill='url(%23paint9_linear_173_14441)'/%3e%3cdefs%3e%3clinearGradient id='paint0_linear_173_14441' x1='18.4943' y1='10.6794' x2='9.69389' y2='19.494' gradientUnits='userSpaceOnUse'%3e%3cstop stop-color='%2300A0FF'/%3e%3cstop offset='0.00657' stop-color='%2300A1FF'/%3e%3cstop offset='0.2601' stop-color='%2300BEFF'/%3e%3cstop offset='0.5122' stop-color='%2300D2FF'/%3e%3cstop offset='0.7604' stop-color='%2300DFFF'/%3e%3cstop offset='1' stop-color='%2300E3FF'/%3e%3c/linearGradient%3e%3clinearGradient id='paint1_linear_173_14441' x1='31.6348' y1='19.9407' x2='11.691' y2='19.9407' gradientUnits='userSpaceOnUse'%3e%3cstop stop-color='%23FFE000'/%3e%3cstop offset='0.4087' stop-color='%23FFBD00'/%3e%3cstop offset='0.7754' stop-color='orange'/%3e%3cstop offset='1' stop-color='%23FF9C00'/%3e%3c/linearGradient%3e%3clinearGradient id='paint2_linear_173_14441' x1='24.2172' y1='23.2425' x2='9.30414' y2='38.0705' gradientUnits='userSpaceOnUse'%3e%3cstop stop-color='%23FF3A44'/%3e%3cstop offset='1' stop-color='%23C31162'/%3e%3c/linearGradient%3e%3clinearGradient id='paint3_linear_173_14441' x1='9.77725' y1='8.25731' x2='16.4237' y2='14.876' gradientUnits='userSpaceOnUse'%3e%3cstop stop-color='%2332A071'/%3e%3cstop offset='0.0685' stop-color='%232DA771'/%3e%3cstop offset='0.4762' stop-color='%2315CF74'/%3e%3cstop offset='0.8009' stop-color='%2306E775'/%3e%3cstop offset='1' stop-color='%2300F076'/%3e%3c/linearGradient%3e%3clinearGradient id='paint4_linear_173_14441' x1='24.2114' y1='25.6084' x2='12.2683' y2='37.5709' gradientUnits='userSpaceOnUse'%3e%3cstop stop-color='%23CC2E36'/%3e%3cstop offset='1' stop-color='%239C0E4E'/%3e%3c/linearGradient%3e%3clinearGradient id='paint5_linear_173_14441' x1='13.3285' y1='10.6804' x2='5.57625' y2='18.4453' gradientUnits='userSpaceOnUse'%3e%3cstop stop-color='%23008DE0'/%3e%3cstop offset='0.00657' stop-color='%23008DE0'/%3e%3cstop offset='0.2601' stop-color='%2300A7E0'/%3e%3cstop offset='0.5122' stop-color='%2300B8E0'/%3e%3cstop offset='0.7604' stop-color='%2300C4E0'/%3e%3cstop offset='1' stop-color='%2300C7E0'/%3e%3c/linearGradient%3e%3clinearGradient id='paint6_linear_173_14441' x1='31.6346' y1='20.0018' x2='11.6929' y2='20.0018' gradientUnits='userSpaceOnUse'%3e%3cstop stop-color='%23E0C500'/%3e%3cstop offset='0.4087' stop-color='%23E0A600'/%3e%3cstop offset='0.7754' stop-color='%23E09100'/%3e%3cstop offset='1' stop-color='%23E08900'/%3e%3c/linearGradient%3e%3clinearGradient id='paint7_linear_173_14441' x1='31.6349' y1='20.0008' x2='11.6933' y2='20.0008' gradientUnits='userSpaceOnUse'%3e%3cstop stop-color='%23FFE840'/%3e%3cstop offset='0.4087' stop-color='%23FFCE40'/%3e%3cstop offset='0.7754' stop-color='%23FFBC40'/%3e%3cstop offset='1' stop-color='%23FFB540'/%3e%3c/linearGradient%3e%3clinearGradient id='paint8_linear_173_14441' x1='13.3201' y1='10.6927' x2='5.8533' y2='17.8475' gradientUnits='userSpaceOnUse'%3e%3cstop stop-color='%2340B8FF'/%3e%3cstop offset='0.00657' stop-color='%2340B9FF'/%3e%3cstop offset='0.2601' stop-color='%2340CEFF'/%3e%3cstop offset='0.5122' stop-color='%2340DDFF'/%3e%3cstop offset='0.7604' stop-color='%2340E7FF'/%3e%3cstop offset='1' stop-color='%2340EAFF'/%3e%3c/linearGradient%3e%3clinearGradient id='paint9_linear_173_14441' x1='9.76302' y1='10.4182' x2='15.0961' y2='15.76' gradientUnits='userSpaceOnUse'%3e%3cstop stop-color='%2365B895'/%3e%3cstop offset='0.0685' stop-color='%2362BD95'/%3e%3cstop offset='0.4762' stop-color='%2350DB97'/%3e%3cstop offset='0.8009' stop-color='%2344ED98'/%3e%3cstop offset='1' stop-color='%2340F498'/%3e%3c/linearGradient%3e%3c/defs%3e%3c/svg%3e" alt="Play Store icon" />
            </a>

            <a
              class="pera-wallet-connect-modal-download-pera-view__footer__button"
              href="https://perawallet.s3-eu-west-3.amazonaws.com/android-releases/app-pera-prod-release-bitrise-signed.apk"
              target="_blank"
              rel="noopener noreferrer">
              <img src="data:image/svg+xml,%3csvg width='24' height='24' viewBox='0 0 24 24' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath d='M3 14V20C3 20.5523 3.44772 21 4 21H20C20.5523 21 21 20.5523 21 20V14' stroke='%232C3559' stroke-width='1.5'/%3e%3cpath d='M11.9998 16V3M11.9998 16L7.47803 11.4783M11.9998 16L16.5215 11.4783' stroke='%232C3559' stroke-width='1.5'/%3e%3c/svg%3e" alt="Download icon" />

              Download APK File
            </a>
          </div>
        </div>
      </div>
    </div>
  `;var Ui=class extends HTMLElement{constructor(){super(),this.attachShadow({mode:"open"}),this.shadowRoot&&(this.shadowRoot.append(ii.content.cloneNode(!0),ri,ai),this.shadowRoot.addEventListener("click",J=>{this.handleAccordion(J)}),this.getAttribute("compact-mode")==="true"&&this.shadowRoot.getElementById("pera-wallet-connect-modal-desktop-mode")?.classList.add("pera-wallet-connect-modal-desktop-mode--compact"))}connectedCallback(){var J;this.renderConnectOptions();const ct=this.getAttribute("should-display-new-badge"),bt=(J=this.shadowRoot)===null||J===void 0?void 0:J.getElementById("pera-extension-new-label");ct==="false"&&bt?.setAttribute("style","display:none"),this.handleChangeView()}renderConnectOptions(){var J;const ct=(J=this.shadowRoot)===null||J===void 0?void 0:J.querySelector(".pera-wallet-connect-modal-desktop-mode__default-view"),bt=this.getAttribute("promote-mobile")==="true",{webWalletOption:vt,mobileWalletOption:Lt,extensionWalletOption:At}=(function(Tt,Et){const ie=`
  <div id="web-wallet-option" class="pera-wallet-accordion-item ${Et||Tt?"":"pera-wallet-accordion-item--active"}  pera-wallet-accordion-item--web-wallet">
            <a class="pera-wallet-accordion-toggle">
              <button class="pera-wallet-accordion-toggle__button"></button>

              <img src="${kn}" class="pera-wallet-accordion-icon" />

              <div class="pera-wallet-accordion-toggle__text">
                Connect With

                <span class="pera-wallet-accordion-toggle__bold-color">
                  Pera Web
                </span>
              </div>
            </a>
  
            <div class="pera-wallet-accordion-item__content">
              <div class="pera-wallet-connect-modal-desktop-mode__web-wallet"><div>
              
              <div
                class="pera-wallet-connect-modal-desktop-mode__web-wallet__logo-wrapper">
                <img src="data:image/svg+xml,%3csvg width='44' height='44' viewBox='0 0 44 44' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3crect x='3.5' y='7.5' width='36' height='26' rx='5.5' stroke='%236B46FE' stroke-width='3'/%3e%3cpath d='M22.4973 14.5237C22.8556 16.041 22.7344 17.3757 22.2267 17.5048C21.719 17.6339 21.0169 16.5085 20.6586 14.9912C20.3003 13.4739 20.4214 12.1392 20.9292 12.0101C21.4369 11.881 22.1389 13.0064 22.4973 14.5237Z' fill='%236B46FE'/%3e%3cpath d='M28.4139 15.8282C27.6204 14.9686 26.0417 15.2016 24.8877 16.3486C23.7338 17.4956 23.4417 19.1222 24.2352 19.9818C25.0287 20.8414 26.6074 20.6084 27.7613 19.4614C28.9153 18.3144 29.2074 16.6878 28.4139 15.8282Z' fill='%236B46FE'/%3e%3cpath d='M22.1027 28.9905C22.6104 28.8614 22.7137 27.4512 22.3334 25.8407C21.9531 24.2303 21.2332 23.0294 20.7254 23.1585C20.2177 23.2876 20.1144 24.6978 20.4947 26.3083C20.875 27.9187 21.5949 29.1196 22.1027 28.9905Z' fill='%236B46FE'/%3e%3cpath d='M16.9269 16.6152C18.3917 17.0567 19.4621 17.8312 19.3176 18.3452C19.1731 18.8591 17.8686 18.9179 16.4037 18.4764C14.9389 18.0349 13.8686 17.2603 14.0131 16.7464C14.1575 16.2324 15.4621 16.1737 16.9269 16.6152Z' fill='%236B46FE'/%3e%3cpath d='M26.4342 22.4188C27.9889 22.8874 29.1322 23.6839 28.9877 24.1979C28.8432 24.7118 27.4657 24.7486 25.911 24.28C24.3563 23.8114 23.213 23.0148 23.3575 22.5009C23.502 21.9869 24.8795 21.9502 26.4342 22.4188Z' fill='%236B46FE'/%3e%3cpath d='M18.5752 21.3404C18.2119 20.9555 17.0205 21.5157 15.914 22.5915C14.8075 23.6673 14.2049 24.8514 14.5682 25.2363C14.9314 25.6211 16.1229 25.061 17.2294 23.9852C18.3359 22.9094 18.9384 21.7253 18.5752 21.3404Z' fill='%236B46FE'/%3e%3cpath d='M16 39C21 39.0001 23.5 39.0001 28 39' stroke='%236B46FE' stroke-width='3' stroke-linecap='round'/%3e%3c/svg%3e" />
              </div>
  
              <p
                class="pera-wallet-connect-modal-desktop-mode__web-wallet__description">
                Connect with Pera Web to continue
              </p>
            </div>
  
            <button
              id="pera-wallet-connect-web-wallet-launch-button"
              class="pera-wallet-connect-modal-desktop-mode__web-wallet__launch-button">
              Launch Pera Web
  
              <img src="${An}" />
            </button>
          </div>`,Me=`
  <div id="mobile-wallet-option" class="pera-wallet-accordion-item ${!Et&&Tt?"pera-wallet-accordion-item--active":""}">
            <a class="pera-wallet-accordion-toggle">
            <button class="pera-wallet-accordion-toggle__button"></button>
  
              <img src="${kn}" class="pera-wallet-accordion-icon" />
  
              <div class="pera-wallet-accordion-toggle__text">
                Connect with
  
                <span class="pera-wallet-accordion-toggle__bold-color">
                  Pera Mobile
                </span>
              </div>
            </a>
  
            <div class="pera-wallet-accordion-item__content">
              <div id="pera-wallet-connect-modal-connect-qr-code" class="pera-wallet-connect-qr-code-wrapper"></div>
  
              <div class="pera-wallet-connect-modal-desktop-mode__download-pera-container">
                <p
                  class="pera-wallet-connect-modal-desktop-mode__download-pera-description">
                    Don’t have Pera Wallet app?
                </p>
  
                <button
                  id="pera-wallet-connect-modal-desktop-mode-download-pera-button"
                  class="pera-wallet-connect-modal-desktop-mode__download-pera-button">
                  <img src="data:image/svg+xml,%3csvg width='16' height='16' viewBox='0 0 16 16' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3crect x='2' y='2' width='4.66667' height='4.66667' rx='1.2' stroke='%236B46FE' stroke-width='1.5'/%3e%3crect x='2' y='9.33203' width='4.66667' height='4.66667' rx='1.2' stroke='%236B46FE' stroke-width='1.5'/%3e%3crect x='9.33325' y='2' width='4.66667' height='4.66667' rx='1.2' stroke='%236B46FE' stroke-width='1.5'/%3e%3cpath d='M8.70581 9.5293H10.9411' stroke='%236B46FE' stroke-width='1.66667' stroke-linejoin='round'/%3e%3cpath d='M13.1765 12.668L14.6667 12.668' stroke='%236B46FE' stroke-width='1.66667' stroke-linejoin='round'/%3e%3cpath d='M13.1765 14L14.6667 14' stroke='%236B46FE' stroke-width='1.66667' stroke-linejoin='round'/%3e%3cpath d='M11.686 14L13.1762 14' stroke='%236B46FE' stroke-width='1.66667' stroke-linejoin='round'/%3e%3cpath d='M12.4314 9.5293H14.6667' stroke='%236B46FE' stroke-width='1.66667' stroke-linejoin='round'/%3e%3cpath d='M8.70581 10.2754H12.4313' stroke='%236B46FE' stroke-width='1.25' stroke-linejoin='round'/%3e%3cpath d='M10.196 11.7656H11.6862' stroke='%236B46FE' stroke-width='1.25' stroke-linejoin='round'/%3e%3cpath d='M10.196 12.5117H11.6862' stroke='%236B46FE' stroke-width='1.25' stroke-linejoin='round'/%3e%3cpath d='M8.70581 13.2539H10.196' stroke='%236B46FE' stroke-width='1.25' stroke-linejoin='round'/%3e%3cpath d='M8.70581 14H10.196' stroke='%236B46FE' stroke-width='1.25' stroke-linejoin='round'/%3e%3cpath d='M10.196 11.0195H12.4313' stroke='%236B46FE' stroke-width='1.25' stroke-linejoin='round'/%3e%3c/svg%3e" alt="QR Icon" />
  
                  Download Pera Wallet
                </button>
              </div>
            </div>
          </div>`,ue=`
  <div id="extension-wallet-option" class="pera-wallet-accordion-item ${Et?"pera-wallet-accordion-item--active":""}">
            <a class="pera-wallet-accordion-toggle">
              <button class="pera-wallet-accordion-toggle__button"></button>

              <img src="${kn}" class="pera-wallet-accordion-icon" />

              <div class="pera-wallet-accordion-toggle__content-with-label">
                <div class="pera-wallet-accordion-toggle__content-with-label__text">
                  Connect With

                  <span class="pera-wallet-accordion-toggle__bold-color">
                    Pera Extension
                  </span>
                </div>

                <span id="pera-extension-new-label" class="pera-wallet-accordion-toggle__label">NEW</span>
              </div>
            </a>

            <div class="pera-wallet-accordion-item__content">
              <div class="pera-wallet-connect-modal-desktop-mode__web-wallet"><div>

              <div
                class="pera-wallet-connect-modal-desktop-mode__web-wallet__logo-wrapper">
                <img src="${Fn}" />
              </div>

              <p
                class="pera-wallet-connect-modal-desktop-mode__web-wallet__description">
                ${Et?"Pera Extension detected in your browser":"Install the Pera Extension to connect directly from your browser"}
              </p>
            </div>

            ${Et?`<button
              id="pera-wallet-connect-extension-launch-button"
              class="pera-wallet-connect-modal-desktop-mode__web-wallet__launch-button">
              Connect with Extension

              <img src="${An}" />
            </button>`:`<a
              id="pera-wallet-connect-extension-install-link"
              class="pera-wallet-connect-modal-desktop-mode__web-wallet__launch-button"
              href="https://chromewebstore.google.com/detail/pera-wallet-extension/placeholder"
              target="_blank"
              rel="noopener noreferrer">
              Install Pera Extension

              <img src="${An}" />
            </a>`}
          </div>`;return{mobileWalletOption:document.createRange().createContextualFragment(Me),webWalletOption:document.createRange().createContextualFragment(ie),extensionWalletOption:document.createRange().createContextualFragment(ue)}})(bt,this.getAttribute("is-extension-available")==="true");this.getAttribute("is-extension-enabled")==="true"&&ct?.appendChild(At),bt?(ct?.appendChild(Lt),ct?.appendChild(vt)):(ct?.appendChild(vt),ct?.appendChild(Lt))}handleChangeView(){var J,ct,bt,vt;const Lt=(J=this.shadowRoot)===null||J===void 0?void 0:J.getElementById("pera-wallet-connect-modal-desktop-mode-download-pera-button"),At=(ct=this.shadowRoot)===null||ct===void 0?void 0:ct.getElementById("pera-wallet-connect-modal-download-pera-view-back-button"),Tt=(bt=this.shadowRoot)===null||bt===void 0?void 0:bt.getElementById("pera-wallet-connect-web-wallet-launch-button");Lt&&Lt.addEventListener("click",()=>{this.onClickDownload()}),At&&At.addEventListener("click",()=>{this.onClickBack()}),Tt&&Tt.addEventListener("click",()=>{this.webWalletConnect()});const Et=(vt=this.shadowRoot)===null||vt===void 0?void 0:vt.getElementById("pera-wallet-connect-extension-launch-button");Et&&Et.addEventListener("click",()=>{typeof window.onExtensionConnect=="function"&&window.onExtensionConnect()}),this.renderQRCode(),this.checkWebWalletAvaliability()}webWalletConnect(){this.getAttribute("is-web-wallet-avaliable")==="true"&&window.onWebWalletConnect()}handleAccordion(J){var ct,bt;if(J.target instanceof Element){if(!J.target.classList.contains("pera-wallet-accordion-toggle__button"))return;if(this.shadowRoot&&(!((ct=J.target.parentElement)===null||ct===void 0)&&ct.parentElement)){const vt=(bt=J.target.parentElement)===null||bt===void 0?void 0:bt.parentElement;if(!vt||vt.classList.contains("pera-wallet-accordion-item--active"))return;const Lt=this.shadowRoot.querySelectorAll(".pera-wallet-accordion-item.pera-wallet-accordion-item--active");for(let At=0;At<Lt.length;At++)Lt[At].classList.remove("pera-wallet-accordion-item--active");vt.classList.toggle("pera-wallet-accordion-item--active")}}}renderQRCode(){var J;const ct=this.getAttribute("is-web-wallet-avaliable"),bt=this.getAttribute("compact-mode")==="true",vt=this.getAttribute("single-account")==="true";let Lt=this.getAttribute("uri");vt&&(Lt=`${Lt}&singleAccount=true`);let At=ct==="false"?250:205;if(bt&&(At=190),Lt){const Tt=new Un.default({width:At,height:At,type:"svg",data:Lt,image:Kn,dotsOptions:{color:"#000",type:"extra-rounded"},imageOptions:{crossOrigin:"anonymous",margin:8},cornersSquareOptions:{type:"extra-rounded"},cornersDotOptions:{type:"dot"}}),Et=(J=this.shadowRoot)===null||J===void 0?void 0:J.getElementById("pera-wallet-connect-modal-connect-qr-code");Et&&Tt.append(Et)}}onClickDownload(){if(this.shadowRoot){const J=this.shadowRoot.getElementById("pera-wallet-connect-modal-desktop-mode");J&&(J.classList.remove("pera-wallet-connect-modal-desktop-mode--default"),J.classList.add("pera-wallet-connect-modal-desktop-mode--download"))}}onClickBack(){if(this.shadowRoot){const J=this.shadowRoot.getElementById("pera-wallet-connect-modal-desktop-mode");J&&(J.classList.add("pera-wallet-connect-modal-desktop-mode--default"),J.classList.remove("pera-wallet-connect-modal-desktop-mode--download"))}}checkWebWalletAvaliability(){var J;this.getAttribute("is-web-wallet-avaliable")==="false"&&((J=this.shadowRoot)===null||J===void 0?void 0:J.querySelector(".pera-wallet-connect-modal-desktop-mode__default-view"))?.classList.add("pera-wallet-connect-modal-desktop-mode__default-view--web-wallet-not-avaliable")}},Ln=`.pera-wallet-connect-modal-touch-screen-mode {
  display: grid;
  grid-template-columns: 1fr;
  gap: 46px;
  padding: 4px;
}

.pera-wallet-connect-modal-touch-screen-mode--pending-message-view {
  gap: 56px;
  grid-template-rows: auto 48px;
  height: 100%;
  padding-bottom: 70px;
}

.pera-wallet-connect-modal-touch-screen-mode__launch-pera-wallet-button,
.pera-wallet-connect-modal-touch-screen-mode__install-pera-wallet-button {
  display: block;
  padding: 14px;
  border-radius: 12px;
  text-decoration: none;
  text-align: center;
  font-size: 14px;
  line-height: 20px;
  letter-spacing: -0.09px;
  font-weight: 500;
}

.pera-wallet-connect-modal-touch-screen-mode__launch-pera-wallet-button {
  margin-bottom: 32px;
  background-color: #6b46fe;
  color: #ffffff;
}

.pera-wallet-connect-modal-touch-screen-mode__install-pera-wallet-button {
  margin-bottom: 20px;
  color: #6a6a81;
  background-color: #ffffff;
  box-shadow: 0px 0px 1px rgba(12, 26, 75, 0.24), 0px 3px 8px -1px rgba(50, 50, 71, 0.05);
}

.pera-wallet-connect-modal-touch-screen-mode__new-to-pera-box {
  position: relative;
  margin-bottom: 32px;
  border-top: 1px solid #e6e8ee;
}

.pera-wallet-connect-modal-touch-screen-mode__new-to-pera-box__text {
  position: absolute;
  top: -25px;
  right: calc(50% - 56px);
  width: 116px;
  color: #69708d;
  background-color: #ffffff;
  font-size: 13px;
  font-weight: 500;
  line-height: 24px;
  letter-spacing: -0.04px;
  text-align: center;
}`;Ae(Ln);var gn=document.createElement("template"),Xi=class extends HTMLElement{constructor(){var J;if(super(),this.attachShadow({mode:"open"}),gn.innerHTML=`
  <div class="pera-wallet-connect-modal-touch-screen-mode">
    <pera-wallet-connect-modal-information-section></pera-wallet-connect-modal-information-section>

    <div>
      <a
        id="pera-wallet-connect-modal-touch-screen-mode-launch-pera-wallet-button"
        class="pera-wallet-connect-modal-touch-screen-mode__launch-pera-wallet-button"
        rel="noopener noreferrer"
        target="_blank">
        Launch Pera Wallet
      </a>

      <div
        class="pera-wallet-connect-modal-touch-screen-mode__new-to-pera-box">
        <p
          class="pera-wallet-connect-modal-touch-screen-mode__new-to-pera-box__text"
          >
          New to Pera?
        </p>
      </div>

      <a
        href="https://perawallet.app/download/"
        class="pera-wallet-connect-modal-touch-screen-mode__install-pera-wallet-button"
        rel="noopener noreferrer"
        target="_blank">
        Install Pera Wallet
      </a>
    </div>
  </div>
`,this.shadowRoot){const ct=document.createElement("style");ct.textContent=Ln,this.shadowRoot.append(gn.content.cloneNode(!0),ct);const bt=(J=this.shadowRoot)===null||J===void 0?void 0:J.getElementById("pera-wallet-connect-modal-touch-screen-mode-launch-pera-wallet-button"),vt=this.getAttribute("uri"),Lt=this.getAttribute("single-account")==="true",At=this.getAttribute("selected-account")||void 0;bt&&vt&&(bt.setAttribute("href",Hi(vt,{singleAccount:Lt,selectedAccount:At})),bt.addEventListener("click",()=>{this.onClickLaunch()}))}}onClickLaunch(){if(gn.innerHTML=`
    <div class="pera-wallet-connect-modal-touch-screen-mode pera-wallet-connect-modal-touch-screen-mode--pending-message-view">
      <pera-wallet-connect-modal-pending-message-section should-use-sound="${this.getAttribute("should-use-sound")}"></pera-wallet-connect-modal-pending-message-section>
    </div>
  `,this.shadowRoot){const J=document.createElement("style");J.textContent=Ln,this.shadowRoot.innerHTML="",this.shadowRoot.append(gn.content.cloneNode(!0),J)}}},si=`@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap");
.pera-wallet-modal {
  --pera-wallet-modal-font-family: "Inter", sans-serif;
  --pera-wallet-modal-compact-width: 380px;
  --pera-wallet-modal-compact-height: 396px;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  position: fixed;
  top: 0;
  right: 0;
  left: 0;
  bottom: 0;
  z-index: 999999;
  width: 100vw;
  height: 100vh;
  background-color: rgba(0, 0, 0, 0.7);
}
.pera-wallet-modal--select-account .pera-wallet-modal__body {
  width: 480px;
  height: 578px;
  background-color: #ffffff;
}
.pera-wallet-modal--mobile .pera-wallet-modal__body {
  position: absolute;
  top: unset;
  bottom: 0;
  left: 0;
  width: 100%;
  max-width: unset;
  padding: 20px;
  background-color: #ffffff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.02), 0 4px 12px rgba(0, 0, 0, 0.03);
  border-radius: 20px 20px 0px 0px;
  animation: 0.3s PeraWalletConnectMobileSlideIn ease-out;
  overflow-y: auto;
  transform: unset;
}
.pera-wallet-modal--mobile .pera-wallet-modal__body::before {
  background-image: unset;
}
.pera-wallet-modal--compact:not(.pera-wallet-modal--mobile) .pera-wallet-modal__body {
  width: var(--pera-wallet-modal-compact-width);
  height: var(--pera-wallet-modal-compact-height);
  padding: 0;
}
.pera-wallet-modal * {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  font-family: var(--pera-wallet-modal-font-family);
  font-smooth: antialiased;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}
.pera-wallet-modal ul,
.pera-wallet-modal ol,
.pera-wallet-modal li {
  list-style-type: none;
}

.pera-wallet-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: auto;
  height: 48px;
  padding: 14px;
  border: none;
  border-radius: 12px;
  outline: none;
  cursor: pointer;
  font-family: var(--pera-wallet-modal-font-family);
  font-size: 14px;
}

.pera-wallet-modal__logo img {
  display: block;
  width: 32px;
}

.pera-wallet-modal__body {
  position: relative;
  top: 50%;
  left: 50%;
  width: 700px;
  max-width: calc(100vw - 80px);
  padding: 28px;
  background-color: #f3f3f7;
  box-shadow: 1px 2px 2px rgba(0, 0, 0, 0.08);
  border-radius: 24px;
  animation: 0.3s PeraWalletConnectSlideIn ease-out;
  transform: translate(-50%, -50%);
}
.pera-wallet-modal__body::before {
  --background-line: #1e0972 0 1.2px, transparent 0 calc(100% - 1.2px), #1e0972;
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: -1;
  content: "";
  background-image: linear-gradient(var(--background-line)), linear-gradient(90deg, var(--background-line));
  background-size: 116px 116px;
  mix-blend-mode: overlay;
  border-radius: 24px;
  opacity: 0.8;
  pointer-events: none;
}

@media (max-width: 767px) {
  .pera-wallet-modal--desktop .pera-wallet-modal__body {
    width: 100%;
    max-width: calc(100vw - 32px);
    padding: 24px;
  }
}
@keyframes PeraWalletConnectSlideIn {
  0% {
    opacity: 0;
    transform: translate(-50%, calc(-50% + 24px));
  }
  100% {
    opacity: 1;
    transform: translate(-50%, -50%);
  }
}
@keyframes PeraWalletConnectMobileSlideIn {
  0% {
    bottom: -30%;
    opacity: 0;
  }
  100% {
    bottom: 0;
    opacity: 1;
  }
}`;Ae(si);var vn=document.createElement("template"),wn=Re()?`${pn} ${pn}--mobile`:`${pn} ${pn}--desktop`,Yi=class extends HTMLElement{constructor(){super(),this.attachShadow({mode:"open"})}connectedCallback(){this.shadowRoot&&this.render()}render(){if(!this.shadowRoot)return;const J=document.createElement("style");J.textContent=si,this.getAttribute("compact-mode")==="true"&&(wn=`${wn} pera-wallet-modal--compact`);const ct=this.getAttribute("single-account")==="true",bt=this.getAttribute("selected-account")||void 0;Re()?(vn.innerHTML=`
          <div class="${wn}">
            <div class="pera-wallet-modal__body" part="body">
              <pera-wallet-modal-header modal-id="${Sn}"></pera-wallet-modal-header/>
        
              <pera-wallet-modal-touch-screen-mode uri="${this.getAttribute("uri")}" should-use-sound="${this.getAttribute("should-use-sound")}" single-account="${ct}" selected-account="${bt}"></pera-wallet-modal-touch-screen-mode>
            </div>
          </div>
        `,this.shadowRoot.append(vn.content.cloneNode(!0),J)):(vn.innerHTML=`
        <div class="${wn}">
          <div class="pera-wallet-modal__body">
            <pera-wallet-modal-header modal-id="${Sn}"></pera-wallet-modal-header/>
      
            <pera-wallet-modal-desktop-mode id="pera-wallet-modal-desktop-mode" uri="${this.getAttribute("uri")}" is-web-wallet-avaliable="${this.getAttribute("is-web-wallet-avaliable")}" should-display-new-badge="${this.getAttribute("should-display-new-badge")}" compact-mode="${this.getAttribute("compact-mode")}" promote-mobile="${this.getAttribute("promote-mobile")}" single-account="${ct}" is-extension-enabled="${this.getAttribute("is-extension-enabled")}" is-extension-available="${this.getAttribute("is-extension-available")}" extension-name="${this.getAttribute("extension-name")}"
        ></pera-wallet-modal-desktop-mode>
          </div>
        </div>
      `,this.shadowRoot.append(vn.content.cloneNode(!0),J))}},oi=`@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap");
.pera-wallet-modal {
  --pera-wallet-modal-font-family: "Inter", sans-serif;
  --pera-wallet-modal-compact-width: 380px;
  --pera-wallet-modal-compact-height: 396px;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  position: fixed;
  top: 0;
  right: 0;
  left: 0;
  bottom: 0;
  z-index: 999999;
  width: 100vw;
  height: 100vh;
  background-color: rgba(0, 0, 0, 0.7);
}
.pera-wallet-modal--select-account .pera-wallet-modal__body {
  width: 480px;
  height: 578px;
  background-color: #ffffff;
}
.pera-wallet-modal--mobile .pera-wallet-modal__body {
  position: absolute;
  top: unset;
  bottom: 0;
  left: 0;
  width: 100%;
  max-width: unset;
  padding: 20px;
  background-color: #ffffff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.02), 0 4px 12px rgba(0, 0, 0, 0.03);
  border-radius: 20px 20px 0px 0px;
  animation: 0.3s PeraWalletConnectMobileSlideIn ease-out;
  overflow-y: auto;
  transform: unset;
}
.pera-wallet-modal--mobile .pera-wallet-modal__body::before {
  background-image: unset;
}
.pera-wallet-modal--compact:not(.pera-wallet-modal--mobile) .pera-wallet-modal__body {
  width: var(--pera-wallet-modal-compact-width);
  height: var(--pera-wallet-modal-compact-height);
  padding: 0;
}
.pera-wallet-modal * {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  font-family: var(--pera-wallet-modal-font-family);
  font-smooth: antialiased;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}
.pera-wallet-modal ul,
.pera-wallet-modal ol,
.pera-wallet-modal li {
  list-style-type: none;
}

.pera-wallet-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: auto;
  height: 48px;
  padding: 14px;
  border: none;
  border-radius: 12px;
  outline: none;
  cursor: pointer;
  font-family: var(--pera-wallet-modal-font-family);
  font-size: 14px;
}

.pera-wallet-modal__logo img {
  display: block;
  width: 32px;
}

.pera-wallet-modal__body {
  position: relative;
  top: 50%;
  left: 50%;
  width: 700px;
  max-width: calc(100vw - 80px);
  padding: 28px;
  background-color: #f3f3f7;
  box-shadow: 1px 2px 2px rgba(0, 0, 0, 0.08);
  border-radius: 24px;
  animation: 0.3s PeraWalletConnectSlideIn ease-out;
  transform: translate(-50%, -50%);
}
.pera-wallet-modal__body::before {
  --background-line: #1e0972 0 1.2px, transparent 0 calc(100% - 1.2px), #1e0972;
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: -1;
  content: "";
  background-image: linear-gradient(var(--background-line)), linear-gradient(90deg, var(--background-line));
  background-size: 116px 116px;
  mix-blend-mode: overlay;
  border-radius: 24px;
  opacity: 0.8;
  pointer-events: none;
}

@media (max-width: 767px) {
  .pera-wallet-modal--desktop .pera-wallet-modal__body {
    width: 100%;
    max-width: calc(100vw - 32px);
    padding: 24px;
  }
}
@keyframes PeraWalletConnectSlideIn {
  0% {
    opacity: 0;
    transform: translate(-50%, calc(-50% + 24px));
  }
  100% {
    opacity: 1;
    transform: translate(-50%, -50%);
  }
}
@keyframes PeraWalletConnectMobileSlideIn {
  0% {
    bottom: -30%;
    opacity: 0;
  }
  100% {
    bottom: 0;
    opacity: 1;
  }
}
.pera-wallet-redirect-modal {
  display: grid;
  grid-template-columns: 1fr;
  gap: 56px;
  grid-template-rows: auto 48px;
  height: 100%;
  padding: 4px;
  padding-bottom: 70px;
}

.pera-wallet-redirect-modal__content {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
}

.pera-wallet-redirect-modal__content__title {
  margin: 20px 0 8px;
  color: #3c3c49;
  font-size: 18px;
  font-weight: 600;
  line-height: 22px;
  letter-spacing: -0.26px;
}

.pera-wallet-redirect-modal__content__description,
.pera-wallet-redirect-modal__content__install-pera-text {
  color: #3c3c49;
  max-width: 271px;
  font-size: 14px;
  font-weight: 400;
  line-height: 24px;
  letter-spacing: -0.09px;
  text-align: center;
}

.pera-wallet-redirect-modal__content__description {
  margin-bottom: 24px;
}

.pera-wallet-redirect-modal__content__install-pera-text__link {
  color: #6b46fe;
  font-size: 14px;
  font-weight: 400;
  line-height: 24px;
  letter-spacing: -0.09px;
  text-align: center;
}

.pera-wallet-redirect-modal__launch-pera-wallet-button {
  display: block;
  padding: 14px;
  color: #ffffff;
  background-color: #6b46fe;
  border-radius: 12px;
  text-decoration: none;
  text-align: center;
  font-size: 14px;
  line-height: 20px;
  letter-spacing: -0.09px;
  font-weight: 500;
}`;Ae(oi);var li=document.createElement("template");li.innerHTML=`
  <div class="pera-wallet-modal pera-wallet-modal--mobile">
    <div class="pera-wallet-modal__body">
      <pera-wallet-modal-header modal-id="${$n}"></pera-wallet-modal-header/>

      <div class="pera-wallet-redirect-modal">
        <div class="pera-wallet-redirect-modal__content">
          <img src="data:image/svg+xml,%3csvg width='120' height='38' viewBox='0 0 120 38' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cg clip-path='url(%23clip0_38844_290434)'%3e%3cpath d='M103.739 28.6746H109.565' stroke='%236B46FE' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/%3e%3cpath d='M112.25 37H100.75C97.5731 37 95 34.2336 95 30.8182V9.18182C95 5.76636 97.5731 3 100.75 3H112.25C115.427 3 118 5.76636 118 9.18182V30.8182C118 34.2336 115.427 37 112.25 37Z' fill='%236B46FE' fill-opacity='0.1' stroke='%236B46FE' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/%3e%3crect y='1' width='36' height='36' rx='7.76829' fill='%236B46FE' fill-opacity='0.1'/%3e%3cpath d='M19.6057 9.47351C20.1851 11.8819 19.9967 14.0022 19.1848 14.2093C18.373 14.4164 17.2452 12.6319 16.6658 10.2235C16.0864 7.81514 16.2748 5.69486 17.0867 5.48775C17.8985 5.28063 19.0263 7.06512 19.6057 9.47351Z' fill='%236B46FE'/%3e%3cpath d='M29.0775 11.5213C27.8045 10.1593 25.2795 10.5358 23.4378 12.3621C21.5961 14.1885 21.1352 16.7732 22.4083 18.1352C23.6814 19.4972 26.2064 19.1207 28.048 17.2943C29.8897 15.4679 30.3506 12.8832 29.0775 11.5213Z' fill='%236B46FE'/%3e%3cpath d='M19.0324 32.4518C19.8443 32.2446 20.0039 30.0045 19.3889 27.4483C18.774 24.8921 17.6173 22.9877 16.8055 23.1948C15.9937 23.402 15.834 25.6421 16.449 28.1983C17.064 30.7545 18.2206 32.6589 19.0324 32.4518Z' fill='%236B46FE'/%3e%3cpath d='M10.7016 12.818C13.0471 13.5132 14.7627 14.739 14.5336 15.5559C14.3045 16.3728 12.2175 16.4714 9.87199 15.7762C7.52653 15.0809 5.81087 13.8551 6.03996 13.0383C6.26906 12.2214 8.35615 12.1228 10.7016 12.818Z' fill='%236B46FE'/%3e%3cpath d='M25.9365 21.9967C28.4259 22.7346 30.2583 23.995 30.0292 24.8119C29.8001 25.6287 27.5963 25.6927 25.1069 24.9548C22.6174 24.2169 20.7851 22.9565 21.0141 22.1397C21.2432 21.3228 23.447 21.2588 25.9365 21.9967Z' fill='%236B46FE'/%3e%3cpath d='M13.3578 20.316C12.775 19.7063 10.8709 20.6007 9.10487 22.3139C7.33879 24.0271 6.37952 25.9102 6.96226 26.5199C7.54501 27.1297 9.4491 26.2352 11.2152 24.522C12.9813 22.8089 13.9405 20.9258 13.3578 20.316Z' fill='%236B46FE'/%3e%3cpath d='M70.2098 10L75.3049 15.0945L52 15.0945' stroke='%23D0CAE7' stroke-width='3'/%3e%3cpath d='M60.7902 29.5945L55.6951 24.5L79 24.5' stroke='%23D0CAE7' stroke-width='3'/%3e%3c/g%3e%3cdefs%3e%3cclipPath id='clip0_38844_290434'%3e%3crect width='120' height='38' fill='white'/%3e%3c/clipPath%3e%3c/defs%3e%3c/svg%3e" />

          <h1 class="pera-wallet-redirect-modal__content__title">
            Can't Launch Pera
          </h1>

          <p class="pera-wallet-redirect-modal__content__description">
            We couldn't redirect you to Pera Wallet automatically. Please try again.
          </p>

          <p class="pera-wallet-redirect-modal__content__install-pera-text">
            Don't have Pera Wallet installed yet?
            <br />
            
            <a
              id="pera-wallet-redirect-modal-download-pera-link"
              class="pera-wallet-redirect-modal__content__install-pera-text__link"
              href="https://perawallet.app/download/"
              rel="noopener noreferrer"
              target="_blank">
              Tap here to install.
            </a>
          </p>
        </div>

        <a
          id="pera-wallet-redirect-modal-launch-pera-link"
          class="pera-wallet-redirect-modal__launch-pera-wallet-button"
          rel="noopener noreferrer"
          target="_blank">
          Launch Pera Wallet
        </a>
      </div>
    </div>
  </div>
`;var Qi=class extends HTMLElement{constructor(){var J,ct;if(super(),this.attachShadow({mode:"open"}),this.shadowRoot){const bt=document.createElement("style");bt.textContent=oi,this.shadowRoot.append(li.content.cloneNode(!0),bt),((J=this.shadowRoot)===null||J===void 0?void 0:J.getElementById("pera-wallet-redirect-modal-download-pera-link"))?.addEventListener("click",()=>{this.onClose()}),((ct=this.shadowRoot)===null||ct===void 0?void 0:ct.getElementById("pera-wallet-redirect-modal-launch-pera-link"))?.addEventListener("click",()=>{this.onClose(),window.open(Wn(),"_blank")})}}connectedCallback(){const J=window.open(Wn(),"_blank");J&&!J.closed&&this.onClose()}onClose(){_n($n)}},hi=`.pera-wallet-connect-modal-information-section {
  padding: 12px;
  padding-right: 0;
}
.pera-wallet-connect-modal-information-section--mobile {
  padding: 0;
}
.pera-wallet-connect-modal-information-section--mobile .pera-wallet-connect-modal-information-section__pera-icon {
  margin-bottom: 16px;
}
.pera-wallet-connect-modal-information-section--mobile .pera-wallet-connect-modal-information-section__connect-pera-title {
  margin-bottom: 8px;
  color: #3c3c49;
  font-size: 18px;
  font-weight: 600;
  line-height: 22px;
  letter-spacing: -0.2px;
}
.pera-wallet-connect-modal-information-section--mobile .pera-wallet-connect-modal-information-section__title {
  margin-bottom: 24px;
  color: #3c3c49;
  font-size: 14px;
  line-height: 24px;
  letter-spacing: -0.09px;
  font-weight: 400;
}
.pera-wallet-connect-modal-information-section--mobile .pera-wallet-connect-modal-information-section__features-item__icon-wrapper {
  background-color: #f2f3f8;
}
.pera-wallet-connect-modal-information-section--mobile .pera-wallet-connect-modal-information-section__features-item__description {
  color: #6a6a81;
}
.pera-wallet-connect-modal-information-section * {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  font-family: var(--pera-wallet-modal-font-family);
  font-smooth: antialiased;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.pera-wallet-connect-modal-information-section__pera-icon {
  margin-bottom: 32px;
}

.pera-wallet-connect-modal-information-section__title {
  margin-bottom: 148px;
  color: #3c3c49;
  font-size: 20px;
  font-weight: 500;
  line-height: 24px;
  letter-spacing: -0.5px;
}

.pera-wallet-connect-modal-information-section__secondary-title {
  margin-bottom: 20px;
  color: #9d9dae;
  font-size: 11px;
  font-weight: 600;
  line-height: 18px;
  letter-spacing: 0.06px;
  text-transform: uppercase;
}

.pera-wallet-connect-modal-information-section__features-item {
  display: grid;
  align-items: center;
  grid-template-columns: 36px auto;
  gap: 16px;
}
.pera-wallet-connect-modal-information-section__features-item:not(:last-of-type) {
  margin-bottom: 24px;
}

.pera-wallet-connect-modal-information-section__features-item__icon-wrapper {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  background-color: #ffffff;
  border-radius: 50%;
}

.pera-wallet-connect-modal-information-section__features-item__description {
  color: #6a6a81;
  font-size: 12px;
  font-weight: 500;
  line-height: 18px;
  letter-spacing: 0.01px;
}

@media (max-width: 767px) {
  .pera-wallet-connect-modal-information-section--desktop {
    padding: 0;
  }
  .pera-wallet-connect-modal-information-section--desktop .pera-wallet-connect-modal-information-section__pera-icon {
    margin-bottom: 12px;
  }
  .pera-wallet-connect-modal-information-section--desktop .pera-wallet-connect-modal-information-section__title {
    margin-bottom: 24px;
    font-size: 16px;
    font-weight: 500;
    line-height: 24px;
    letter-spacing: -0.26px;
  }
  .pera-wallet-connect-modal-information-section--desktop .pera-wallet-connect-modal-information-section__features-item {
    display: none;
  }
  .pera-wallet-connect-modal-information-section__secondary-title {
    display: none;
  }
}`;Ae(hi);var pi=document.createElement("template");pi.innerHTML=`
  <section class="${Re()?"pera-wallet-connect-modal-information-section pera-wallet-connect-modal-information-section--mobile":"pera-wallet-connect-modal-information-section pera-wallet-connect-modal-information-section--desktop"}">
    <img
      id="pera-wallet-connect-modal-information-section-pera-icon"
      src="${Fn}"
      class="pera-wallet-connect-modal-information-section__pera-icon"
      alt="Pera Wallet Logo"
    />

    <h1 id="pera-wallet-connect-modal-information-section-connect-pera-mobile" class="pera-wallet-connect-modal-information-section__connect-pera-title">
        Connect to Pera Wallet
    </h1>

    <h1 class="pera-wallet-connect-modal-information-section__title">
      Simply the best Algorand wallet.
    </h1>

    <h2 id="pera-wallet-connect-modal-information-section-secondary-title" class="pera-wallet-connect-modal-information-section__secondary-title">
      Features
    </h2>

    <ul>
      <li class="pera-wallet-connect-modal-information-section__features-item">
        <div class="pera-wallet-connect-modal-information-section__features-item__icon-wrapper">
          <img src="data:image/svg+xml,%3csvg width='20' height='21' viewBox='0 0 20 21' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath d='M2.5 10.1378C2.5 10.8378 3.025 11.6461 3.66667 11.9294L9.325 14.4461C9.75833 14.6378 10.25 14.6378 10.675 14.4461L16.3333 11.9294C16.975 11.6461 17.5 10.8378 17.5 10.1378M2.5 14.3044C2.5 15.0794 2.95833 15.7794 3.66667 16.0961L9.325 18.6128C9.75833 18.8044 10.25 18.8044 10.675 18.6128L16.3333 16.0961C17.0417 15.7794 17.5 15.0794 17.5 14.3044M10.8417 3.4043L15.7583 5.58763C17.175 6.21263 17.175 7.24596 15.7583 7.87096L10.8417 10.0543C10.2833 10.3043 9.36668 10.3043 8.80835 10.0543L3.89168 7.87096C2.47502 7.24596 2.47502 6.21263 3.89168 5.58763L8.80835 3.4043C9.36668 3.1543 10.2833 3.1543 10.8417 3.4043Z' stroke='%239D9DAE' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/%3e%3c/svg%3e" alt="Layer Icon" />
        </div>
        
        <p
          class="pera-wallet-connect-modal-information-section__features-item__description">
          Connect to any Algorand dApp securely
        </p>
      </li>

      <li class="pera-wallet-connect-modal-information-section__features-item">
        <div
          class="pera-wallet-connect-modal-information-section__features-item__icon-wrapper">
          <img src="data:image/svg+xml,%3csvg width='24' height='25' viewBox='0 0 24 25' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath d='M9.58033 12.3109C9.28744 12.018 8.81257 12.018 8.51967 12.3109C8.22678 12.6038 8.22678 13.0787 8.51967 13.3716L9.58033 12.3109ZM10.66 14.4512L10.1297 14.9816C10.4226 15.2745 10.8974 15.2745 11.1903 14.9816L10.66 14.4512ZM15.4903 10.6816C15.7832 10.3887 15.7832 9.91381 15.4903 9.62092C15.1974 9.32803 14.7226 9.32803 14.4297 9.62092L15.4903 10.6816ZM19.84 8.09125C19.84 8.50546 20.1758 8.84125 20.59 8.84125C21.0042 8.84125 21.34 8.50546 21.34 8.09125H19.84ZM18.5 5.07125L18.2368 5.77355L18.2373 5.77375L18.5 5.07125ZM13.51 3.20125L13.7732 2.49894L13.7724 2.49866L13.51 3.20125ZM10.49 3.20125L10.2276 2.49865L10.2256 2.49941L10.49 3.20125ZM5.5 5.08125L5.76268 5.78375L5.76442 5.78309L5.5 5.08125ZM5.14 18.9612L4.69102 19.562L4.69135 19.5623L5.14 18.9612ZM9.44 22.1713L9.89069 21.5718L9.88866 21.5702L9.44 22.1713ZM14.58 22.1713L14.1313 21.5702L14.1293 21.5718L14.58 22.1713ZM18.88 18.9612L19.3287 19.5623L19.329 19.562L18.88 18.9612ZM21.36 8.09125C21.36 7.67704 21.0242 7.34125 20.61 7.34125C20.1958 7.34125 19.86 7.67704 19.86 8.09125H21.36ZM8.51967 13.3716L10.1297 14.9816L11.1903 13.9209L9.58033 12.3109L8.51967 13.3716ZM11.1903 14.9816L15.4903 10.6816L14.4297 9.62092L10.1297 13.9209L11.1903 14.9816ZM21.34 8.09125C21.34 7.29392 21.0398 6.50041 20.5931 5.85456C20.1463 5.20881 19.5097 4.64807 18.7627 4.36875L18.2373 5.77375C18.6403 5.92443 19.0487 6.25869 19.3595 6.70794C19.6702 7.15709 19.84 7.65858 19.84 8.09125H21.34ZM18.7632 4.36895L13.7732 2.49895L13.2468 3.90355L18.2368 5.77355L18.7632 4.36895ZM13.7724 2.49866C13.2479 2.30277 12.6051 2.21875 12 2.21875C11.3949 2.21875 10.7521 2.30277 10.2276 2.49866L10.7524 3.90384C11.0579 3.78973 11.5101 3.71875 12 3.71875C12.4899 3.71875 12.9421 3.78973 13.2476 3.90384L13.7724 2.49866ZM10.2256 2.49941L5.23558 4.37941L5.76442 5.78309L10.7544 3.90309L10.2256 2.49941ZM5.23733 4.37875C4.49043 4.65803 3.85398 5.2186 3.40741 5.86265C2.96095 6.50656 2.66 7.2978 2.66 8.09125H4.16C4.16 7.6647 4.32906 7.16594 4.64009 6.71735C4.95103 6.2689 5.35957 5.93447 5.76268 5.78375L5.23733 4.37875ZM2.66 8.09125V15.5212H4.16V8.09125H2.66ZM2.66 15.5212C2.66 16.2602 2.8989 17.059 3.24874 17.7545C3.59871 18.4503 4.09802 19.1188 4.69102 19.562L5.58899 18.3605C5.23198 18.0937 4.86629 17.6322 4.58877 17.0805C4.31111 16.5285 4.16 15.9623 4.16 15.5212H2.66ZM4.69135 19.5623L8.99135 22.7723L9.88866 21.5702L5.58866 18.3602L4.69135 19.5623ZM8.98932 22.7707C9.84721 23.4157 10.9462 23.7163 12.01 23.7163C13.0738 23.7163 14.1728 23.4157 15.0307 22.7707L14.1293 21.5718C13.5772 21.9868 12.8112 22.2163 12.01 22.2163C11.2088 22.2163 10.4428 21.9868 9.89068 21.5718L8.98932 22.7707ZM15.0287 22.7723L19.3287 19.5623L18.4313 18.3602L14.1313 21.5702L15.0287 22.7723ZM19.329 19.562C19.922 19.1188 20.4213 18.4503 20.7713 17.7545C21.1211 17.059 21.36 16.2602 21.36 15.5212H19.86C19.86 15.9623 19.7089 16.5285 19.4312 17.0805C19.1537 17.6322 18.788 18.0937 18.431 18.3605L19.329 19.562ZM21.36 15.5212V8.09125H19.86V15.5212H21.36Z' fill='%239D9DAE'/%3e%3c/svg%3e" alt="Tick Icon" />
        </div>

        <p
          class="pera-wallet-connect-modal-information-section__features-item__description">
          Your private keys are safely stored locally
        </p>
      </li>

      <li class="pera-wallet-connect-modal-information-section__features-item">
        <div
          class="pera-wallet-connect-modal-information-section__features-item__icon-wrapper">
          <img src="data:image/svg+xml,%3csvg width='20' height='21' viewBox='0 0 20 21' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath d='M18.05 9.67014L17.3198 9.49894L18.05 9.67014ZM17.2333 13.1535L16.5031 12.9823L16.5029 12.9835L17.2333 13.1535ZM12.55 17.1285L12.6218 16.3818L12.6098 16.3809L12.55 17.1285ZM11.2 16.9035L11.376 16.1744L11.3737 16.1739L11.2 16.9035ZM9.8 16.5701L9.97372 15.8405L9.97324 15.8404L9.8 16.5701ZM6.06667 10.5451L6.79687 10.7163L6.79696 10.7159L6.06667 10.5451ZM6.88334 7.05347L6.15327 6.88169L6.15304 6.88267L6.88334 7.05347ZM7.5 5.22014L8.17303 5.55114L8.17523 5.54659L7.5 5.22014ZM12.9167 3.32014L12.744 4.05L12.7461 4.05049L12.9167 3.32014ZM14.3083 3.64514L14.4791 2.91485L14.4789 2.91479L14.3083 3.64514ZM10.5917 18.0285L10.359 17.3155L10.3572 17.3161L10.5917 18.0285ZM9.27501 18.4618L9.50516 19.1756L9.50947 19.1742L9.27501 18.4618ZM3.15001 15.3285L2.43654 15.5597L2.43672 15.5603L3.15001 15.3285ZM2.08334 12.0368L1.36953 12.267L1.36987 12.268L2.08334 12.0368ZM5.20834 5.91182L5.43849 6.62565L5.44281 6.62423L5.20834 5.91182ZM6.52501 5.47848L6.29831 4.76352L6.29055 4.76608L6.52501 5.47848ZM10.7177 7.35149C10.3162 7.24967 9.90818 7.49261 9.80635 7.89411C9.70453 8.29561 9.94746 8.70364 10.349 8.80546L10.7177 7.35149ZM14.3906 9.83046C14.7921 9.93229 15.2002 9.68935 15.302 9.28785C15.4038 8.88635 15.1609 8.47832 14.7594 8.37649L14.3906 9.83046ZM9.90211 10.5768C9.50076 10.4743 9.09238 10.7167 8.98996 11.118C8.88755 11.5194 9.12988 11.9278 9.53124 12.0302L9.90211 10.5768ZM11.9479 12.6469C12.3493 12.7493 12.7576 12.5069 12.8601 12.1056C12.9625 11.7042 12.7201 11.2958 12.3188 11.1934L11.9479 12.6469ZM17.3198 9.49894L16.5031 12.9823L17.9635 13.3247L18.7802 9.84133L17.3198 9.49894ZM16.5029 12.9835C16.168 14.4224 15.6979 15.2955 15.1165 15.793C14.5605 16.2688 13.7912 16.4944 12.6218 16.3819L12.4782 17.875C13.9088 18.0126 15.1312 17.7548 16.0918 16.9327C17.0271 16.1323 17.5986 14.8928 17.9638 13.3234L16.5029 12.9835ZM12.6098 16.3809C12.2388 16.3512 11.8281 16.2835 11.376 16.1744L11.024 17.6325C11.5386 17.7567 12.0279 17.8391 12.4902 17.8761L12.6098 16.3809ZM11.3737 16.1739L9.97372 15.8405L9.62629 17.2997L11.0263 17.6331L11.3737 16.1739ZM9.97324 15.8404C8.30732 15.4449 7.40652 14.876 6.96107 14.1588C6.51616 13.4425 6.40566 12.385 6.79687 10.7163L5.33647 10.3739C4.91101 12.1887 4.92968 13.7311 5.68685 14.9502C6.44349 16.1685 7.81769 16.8704 9.62676 17.2999L9.97324 15.8404ZM6.79696 10.7159L7.61363 7.22428L6.15304 6.88267L5.33638 10.3743L6.79696 10.7159ZM7.6134 7.22525C7.77277 6.54795 7.95691 5.99053 8.17301 5.55113L6.82699 4.88915C6.54309 5.46641 6.32724 6.14234 6.15327 6.88169L7.6134 7.22525ZM8.17523 5.54659C8.59604 4.67619 9.11898 4.20234 9.77488 3.97598C10.4657 3.73759 11.4133 3.73525 12.744 4.05L13.0893 2.59028C11.6367 2.2467 10.3635 2.18603 9.28554 2.55805C8.17269 2.94211 7.37896 3.74743 6.82478 4.89369L8.17523 5.54659ZM12.7461 4.05049L14.1378 4.37549L14.4789 2.91479L13.0872 2.58979L12.7461 4.05049ZM14.1375 4.37543C15.8111 4.76687 16.7126 5.33603 17.1575 6.05304C17.6023 6.77006 17.7112 7.82942 17.3198 9.49894L18.7802 9.84133C19.2054 8.02753 19.1893 6.48272 18.4321 5.26224C17.6749 4.04175 16.2972 3.34008 14.4791 2.91485L14.1375 4.37543ZM12.1294 16.5075C11.6911 16.8045 11.1123 17.0697 10.359 17.3155L10.8243 18.7415C11.6544 18.4706 12.3756 18.1525 12.9706 17.7494L12.1294 16.5075ZM10.3572 17.3161L9.04055 17.7494L9.50947 19.1742L10.8261 18.7409L10.3572 17.3161ZM9.04486 17.748C7.46037 18.2589 6.43607 18.2362 5.71663 17.8681C4.99693 17.4999 4.37829 16.6816 3.8633 15.0967L2.43672 15.5603C2.99673 17.2837 3.78642 18.5654 5.03339 19.2035C6.28062 19.8416 7.78131 19.7314 9.50516 19.1756L9.04486 17.748ZM3.86348 15.0973L2.79682 11.8056L1.36987 12.268L2.43654 15.5597L3.86348 15.0973ZM2.79716 11.8067C2.28607 10.2215 2.3068 9.19457 2.67362 8.4739C3.03983 7.75443 3.85506 7.13616 5.43849 6.62563L4.9782 5.198C3.25329 5.75414 1.97269 6.54421 1.33682 7.79348C0.701551 9.04157 0.813948 10.5438 1.36953 12.267L2.79716 11.8067ZM5.44281 6.62423L6.75947 6.19089L6.29055 4.76608L4.97388 5.19941L5.44281 6.62423ZM6.75169 6.19341C7.08205 6.08866 7.37424 6.00724 7.63942 5.95707L7.36058 4.48321C7.00909 4.54971 6.6513 4.65164 6.29833 4.76356L6.75169 6.19341ZM10.349 8.80546L14.3906 9.83046L14.7594 8.37649L10.7177 7.35149L10.349 8.80546ZM9.53124 12.0302L11.9479 12.6469L12.3188 11.1934L9.90211 10.5768L9.53124 12.0302Z' fill='%239D9DAE'/%3e%3c/svg%3e" alt="Note Icon" />
        </div>

        <p
          class="pera-wallet-connect-modal-information-section__features-item__description">
          View NFTs, buy and swap crypto and more
        </p>
      </li>
    </ul>
  </section>
`;var Ki=class extends HTMLElement{constructor(){var J,ct,bt,vt;super(),this.attachShadow({mode:"open"});const Lt=((J=document.querySelector("pera-wallet-connect-modal"))===null||J===void 0?void 0:J.getAttribute("compact-mode"))==="true";if(this.shadowRoot&&(!Lt&&!Re()||Re())){const At=document.createElement("style");At.textContent=hi,this.shadowRoot.append(pi.content.cloneNode(!0),At),Re()?(ct=this.shadowRoot.getElementById("pera-wallet-connect-modal-information-section-title"))===null||ct===void 0||ct.setAttribute("style","display: none;"):((bt=this.shadowRoot.getElementById("pera-wallet-connect-modal-information-section-pera-icon"))===null||bt===void 0||bt.setAttribute("src","data:image/svg+xml,%3csvg width='84' height='38' viewBox='0 0 84 38' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath d='M19.806 8.62773C20.4416 11.2609 20.2268 13.5772 19.3262 13.8012C18.4256 14.0253 17.1803 12.0723 16.5448 9.43906C15.9092 6.80585 16.1241 4.48959 17.0246 4.26555C17.9252 4.04151 19.1705 5.99452 19.806 8.62773Z' fill='%233C3C49'/%3e%3cpath d='M30.3007 10.8917C28.8932 9.3999 26.0929 9.80424 24.0461 11.7948C21.9994 13.7853 21.4812 16.6082 22.8887 18.1C24.2962 19.5917 27.0964 19.1874 29.1432 17.1969C31.1899 15.2064 31.7082 12.3834 30.3007 10.8917Z' fill='%233C3C49'/%3e%3cpath d='M19.1061 33.734C20.0067 33.5099 20.1899 31.0627 19.5153 28.2678C18.8408 25.473 17.5639 23.3889 16.6633 23.613C15.7627 23.837 15.5795 26.2843 16.2541 29.0791C16.9286 31.874 18.2056 33.958 19.1061 33.734Z' fill='%233C3C49'/%3e%3cpath d='M9.92571 12.2574C12.5239 13.0236 14.4224 14.3678 14.1662 15.2597C13.9099 16.1517 11.5959 16.2536 8.99771 15.4874C6.3995 14.7212 4.50098 13.377 4.75724 12.4851C5.0135 11.5931 7.3275 11.4912 9.92571 12.2574Z' fill='%233C3C49'/%3e%3cpath d='M26.7892 22.3292C29.5469 23.1424 31.5747 24.5247 31.3184 25.4167C31.0621 26.3086 28.6189 26.3724 25.8612 25.5592C23.1035 24.7459 21.0757 23.3636 21.3319 22.4717C21.5882 21.5797 24.0315 21.5159 26.7892 22.3292Z' fill='%233C3C49'/%3e%3cpath d='M12.8493 20.4577C12.205 19.7898 10.0916 20.7619 8.12896 22.6289C6.16631 24.4959 5.09759 26.5509 5.7419 27.2188C6.38622 27.8867 8.49958 26.9146 10.4622 25.0476C12.4249 23.1806 13.4936 21.1256 12.8493 20.4577Z' fill='%233C3C49'/%3e%3cpath d='M41.691 12.5347V11.9635H39.3366V27.1957H41.691V23.0915C41.691 22.6472 41.691 22.2876 41.6482 21.801H41.691C42.5471 23.1973 44.0026 23.9377 45.7148 23.9377C48.6043 23.9377 51.1299 21.7587 51.1299 17.7179C51.1299 13.7617 48.6043 11.625 45.7148 11.625C44.0668 11.625 42.6113 12.3443 41.691 13.7617H41.6482C41.691 13.2963 41.691 12.9578 41.691 12.5347ZM45.1155 21.9279C42.9324 21.9068 41.6696 20.0662 41.6696 17.6967C41.6696 15.4542 42.9324 13.656 45.1155 13.6348C47.2559 13.6137 48.6685 15.2638 48.6685 17.7179C48.6685 20.2354 47.2559 21.9491 45.1155 21.9279Z' fill='%233C3C49'/%3e%3cpath d='M63.4932 16.7236C63.4932 13.8041 61.1388 11.625 57.9283 11.625C54.5037 11.625 52.1279 13.931 52.1279 17.7814C52.1279 21.4836 54.4609 23.9377 57.9283 23.9377C60.7749 23.9377 62.8939 22.2876 63.3862 20.0239H60.8177C60.4111 21.1663 59.2981 21.9279 57.9283 21.9279C56.1732 21.9279 54.889 20.6797 54.6107 18.6064H63.4932V16.7236ZM57.9283 13.6348C59.662 13.6348 60.8606 14.8195 61.1174 16.5332H54.6321C54.9318 14.883 56.1518 13.6348 57.9283 13.6348Z' fill='%233C3C49'/%3e%3cpath d='M65.224 23.5992H67.5784V17.0409C67.5784 14.7984 68.8198 13.6348 70.7462 13.6348H72.009V11.625H71.003C69.2693 11.625 68.1991 12.7674 67.5784 13.7617H67.5356V11.9635H65.224V23.5992Z' fill='%233C3C49'/%3e%3cpath d='M83.0154 21.5683C82.6944 21.5683 82.5445 21.3779 82.5445 20.9971V15.8773C82.5445 13.4233 81.3459 11.625 77.8144 11.625C74.3898 11.625 72.8273 13.3175 72.6561 15.7292H75.0105C75.1603 14.4176 76.2091 13.6348 77.8144 13.6348C79.1842 13.6348 80.1259 14.2272 80.1259 15.158C80.1259 15.9196 79.5909 16.3851 77.8358 16.3851H76.894C74.0901 16.3851 72.2066 17.5063 72.2066 20.0662C72.2066 22.753 74.1972 23.98 76.5301 23.98C78.2638 23.98 79.7407 23.2184 80.3186 21.5894C80.3828 22.7742 81.1747 23.5992 82.673 23.5992H84V21.5683H83.0154ZM80.1902 18.1833C80.1902 20.8067 78.7561 21.9491 76.9154 21.9491C75.3101 21.9491 74.668 21.0182 74.668 20.0662C74.668 19.1565 75.2245 18.416 76.9368 18.416H77.2793C78.9273 18.416 79.9547 17.8448 80.1688 16.8505H80.1902V18.1833Z' fill='%233C3C49'/%3e%3c/svg%3e"),(vt=this.shadowRoot.getElementById("pera-wallet-connect-modal-information-section-connect-pera-mobile"))===null||vt===void 0||vt.setAttribute("style","display: none;"))}}},En=`@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap");
.pera-wallet-modal {
  --pera-wallet-modal-font-family: "Inter", sans-serif;
  --pera-wallet-modal-compact-width: 380px;
  --pera-wallet-modal-compact-height: 396px;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  position: fixed;
  top: 0;
  right: 0;
  left: 0;
  bottom: 0;
  z-index: 999999;
  width: 100vw;
  height: 100vh;
  background-color: rgba(0, 0, 0, 0.7);
}
.pera-wallet-modal--select-account .pera-wallet-modal__body {
  width: 480px;
  height: 578px;
  background-color: #ffffff;
}
.pera-wallet-modal--mobile .pera-wallet-modal__body {
  position: absolute;
  top: unset;
  bottom: 0;
  left: 0;
  width: 100%;
  max-width: unset;
  padding: 20px;
  background-color: #ffffff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.02), 0 4px 12px rgba(0, 0, 0, 0.03);
  border-radius: 20px 20px 0px 0px;
  animation: 0.3s PeraWalletConnectMobileSlideIn ease-out;
  overflow-y: auto;
  transform: unset;
}
.pera-wallet-modal--mobile .pera-wallet-modal__body::before {
  background-image: unset;
}
.pera-wallet-modal--compact:not(.pera-wallet-modal--mobile) .pera-wallet-modal__body {
  width: var(--pera-wallet-modal-compact-width);
  height: var(--pera-wallet-modal-compact-height);
  padding: 0;
}
.pera-wallet-modal * {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  font-family: var(--pera-wallet-modal-font-family);
  font-smooth: antialiased;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}
.pera-wallet-modal ul,
.pera-wallet-modal ol,
.pera-wallet-modal li {
  list-style-type: none;
}

.pera-wallet-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: auto;
  height: 48px;
  padding: 14px;
  border: none;
  border-radius: 12px;
  outline: none;
  cursor: pointer;
  font-family: var(--pera-wallet-modal-font-family);
  font-size: 14px;
}

.pera-wallet-modal__logo img {
  display: block;
  width: 32px;
}

.pera-wallet-modal__body {
  position: relative;
  top: 50%;
  left: 50%;
  width: 700px;
  max-width: calc(100vw - 80px);
  padding: 28px;
  background-color: #f3f3f7;
  box-shadow: 1px 2px 2px rgba(0, 0, 0, 0.08);
  border-radius: 24px;
  animation: 0.3s PeraWalletConnectSlideIn ease-out;
  transform: translate(-50%, -50%);
}
.pera-wallet-modal__body::before {
  --background-line: #1e0972 0 1.2px, transparent 0 calc(100% - 1.2px), #1e0972;
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: -1;
  content: "";
  background-image: linear-gradient(var(--background-line)), linear-gradient(90deg, var(--background-line));
  background-size: 116px 116px;
  mix-blend-mode: overlay;
  border-radius: 24px;
  opacity: 0.8;
  pointer-events: none;
}

@media (max-width: 767px) {
  .pera-wallet-modal--desktop .pera-wallet-modal__body {
    width: 100%;
    max-width: calc(100vw - 32px);
    padding: 24px;
  }
}
@keyframes PeraWalletConnectSlideIn {
  0% {
    opacity: 0;
    transform: translate(-50%, calc(-50% + 24px));
  }
  100% {
    opacity: 1;
    transform: translate(-50%, -50%);
  }
}
@keyframes PeraWalletConnectMobileSlideIn {
  0% {
    bottom: -30%;
    opacity: 0;
  }
  100% {
    bottom: 0;
    opacity: 1;
  }
}
.pera-wallet-connect-modal-pending-message-section {
  display: grid;
  grid-template-columns: 1fr;
  grid-template-rows: auto 48px;
  gap: 56px;
  height: 100%;
  padding: 4px;
  padding-bottom: 70px;
}

.pera-wallet-connect-modal-pending-message {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  text-align: center;
}
.pera-wallet-connect-modal-pending-message--try-again-view {
  display: flex;
  justify-content: space-between;
  flex-direction: column;
  height: 100%;
  margin-top: 10px;
}
.pera-wallet-connect-modal-pending-message--try-again-view__title {
  margin: 16px 0 12px;
  color: #3c3c49;
  font-size: 18px;
  font-weight: 500;
  line-height: 24px;
  letter-spacing: -0.26px;
}
.pera-wallet-connect-modal-pending-message--try-again-view__description {
  color: #6a6a81;
  font-size: 14px;
  font-weight: 400;
  line-height: 24px;
  letter-spacing: -0.01px;
}
.pera-wallet-connect-modal-pending-message--try-again-view__button {
  display: block;
  width: 100%;
  padding: 14px;
  border-radius: 12px;
  text-decoration: none;
  text-align: center;
  font-size: 14px;
  line-height: 20px;
  letter-spacing: -0.09px;
  font-weight: 500;
  color: #ffffff;
  background-color: #6b46fe;
  border: none;
}
.pera-wallet-connect-modal-pending-message--try-again-view__resolving-anchor {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  padding: 16px;
  background: #ffffff;
  box-shadow: 0px 0px 1px rgba(12, 26, 75, 0.24), 0px 3px 8px -1px rgba(50, 50, 71, 0.05);
  border-radius: 12px;
  text-decoration: none;
}
.pera-wallet-connect-modal-pending-message--try-again-view__resolving-anchor__image {
  width: 24px;
  height: 24px;
}
.pera-wallet-connect-modal-pending-message--try-again-view__resolving-anchor__title-wrapper {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 4px;
}
.pera-wallet-connect-modal-pending-message--try-again-view__resolving-anchor__title {
  margin: 0;
  font-size: 14px;
  font-weight: 500;
  line-height: 20px;
  letter-spacing: -0.1px;
  color: #3c3c49;
}
.pera-wallet-connect-modal-pending-message--try-again-view__resolving-anchor__description {
  /* stylelint-disable value-no-vendor-prefix */
  /* stylelint-disable  property-no-vendor-prefix */
  display: -webkit-box;
  max-width: 100%;
  -webkit-line-clamp: 2;
  /* autoprefixer: ignore next */
  -webkit-box-orient: vertical;
  overflow: hidden;
  /* stylelint-enable value-no-vendor-prefix */
  /* stylelint-enable property-no-vendor-prefix */
  margin: 0;
  font-size: 12px;
  font-weight: 400;
  line-height: 18px;
  letter-spacing: 0.01px;
  color: #9d9dae;
}

.pera-wallet-connect-modal-pending-message__animation-wrapper {
  width: 56px;
  height: 56px;
  background-color: #6b46fe;
  border-radius: 50%;
}

.pera-wallet-connect-modal-pending-message__text {
  max-width: 271px;
  margin-top: 24px;
  color: #3c3c49;
  font-size: 18px;
  font-weight: 500;
  line-height: 28px;
  letter-spacing: -0.26px;
}

.pera-wallet-connect-modal-pending-message__cancel-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  padding: 14px;
  color: #6a6a81;
  background-color: #ffffff;
  box-shadow: 0px 0px 1px rgba(12, 26, 75, 0.24), 0px 3px 8px -1px rgba(50, 50, 71, 0.05);
  border-radius: 12px;
  text-decoration: none;
  text-align: center;
  font-size: 14px;
  line-height: 20px;
  letter-spacing: -0.09px;
  font-weight: 500;
  border: none;
}`;Ae(En);var yn=document.createElement("template");yn.innerHTML=`
  <div class="pera-wallet-connect-modal-pending-message-section">
    <div class="pera-wallet-connect-modal-pending-message">
      <div id="pera-wallet-connect-modal-pending-message-animation-wrapper" class="pera-wallet-connect-modal-pending-message__animation-wrapper"></div>

      <div class="pera-wallet-connect-modal-pending-message__text">
        Please wait while we connect you to Pera Wallet
      </div>
    </div>

    <button
      id="pera-wallet-connect-modal-pending-message-cancel-button"
      class="pera-wallet-button pera-wallet-connect-modal-pending-message__cancel-button">
        Cancel
    </button>
  </div>

  <div id="pera-wallet-connect-modal-pending-message-audio-wrapper"></div>
`;var Ji=`
  <div class="pera-wallet-connect-modal-pending-message--try-again-view">
    <div>
      <img src="${Fn}" alt="Pera Wallet Logo" />

      <h1 class="pera-wallet-connect-modal-pending-message--try-again-view__title">
        Couldn’t establish connection
      </h1>

      <p class="pera-wallet-connect-modal-pending-message--try-again-view__description">
        Having issues? Before trying again, make sure to read the support article below and apply the possible solutions.
      </p>
    </div>

    <div>
      <a
        href="https://support.perawallet.app/en/article/resolving-walletconnect-issues-1tolptm/"
        target="_blank"
        rel="noopener noreferrer"
        class="pera-wallet-connect-modal-pending-message--try-again-view__resolving-anchor">
        <img
          class="pera-wallet-connect-modal-pending-message--try-again-view__resolving-anchor__image"
          src="data:image/svg+xml,%3csvg width='24' height='24' viewBox='0 0 24 24' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath fill-rule='evenodd' clip-rule='evenodd' d='M8 22.3199C7.72 22.3199 7.42998 22.2499 7.16998 22.1099C6.59998 21.8099 6.25 21.2099 6.25 20.5699V19.15C3.23 18.84 1.25 16.6199 1.25 13.4399V7.43994C1.25 3.99994 3.56 1.68994 7 1.68994H17C20.44 1.68994 22.75 3.99994 22.75 7.43994V13.4399C22.75 16.8799 20.44 19.1899 17 19.1899H13.23L8.96997 22.03C8.67997 22.22 8.34 22.3199 8 22.3199ZM7 3.17993C4.42 3.17993 2.75 4.84993 2.75 7.42993V13.43C2.75 16.01 4.42 17.68 7 17.68C7.41 17.68 7.75 18.02 7.75 18.43V20.56C7.75 20.69 7.83 20.75 7.88 20.78C7.93001 20.81 8.03001 20.84 8.14001 20.77L12.59 17.81C12.71 17.73 12.86 17.68 13.01 17.68H17.01C19.59 17.68 21.26 16.01 21.26 13.43V7.42993C21.26 4.84993 19.59 3.17993 17.01 3.17993H7ZM11.9998 12.11C11.5898 12.11 11.2498 11.77 11.2498 11.36V11.15C11.2498 10.0038 12.0798 9.4336 12.4082 9.20798L12.4198 9.20001C12.7898 8.95001 12.9098 8.78002 12.9098 8.52002C12.9098 8.02002 12.4998 7.60999 11.9998 7.60999C11.4998 7.60999 11.0898 8.02002 11.0898 8.52002C11.0898 8.93002 10.7498 9.27002 10.3398 9.27002C9.92984 9.27002 9.58984 8.93002 9.58984 8.52002C9.58984 7.19002 10.6698 6.10999 11.9998 6.10999C13.3298 6.10999 14.4098 7.19002 14.4098 8.52002C14.4098 9.66002 13.5698 10.23 13.2598 10.44C12.8698 10.7 12.7498 10.87 12.7498 11.15V11.36C12.7498 11.78 12.4098 12.11 11.9998 12.11ZM11.25 13.85C11.25 14.26 11.58 14.6 12 14.6C12.42 14.6 12.75 14.26 12.75 13.85C12.75 13.44 12.41 13.1 12 13.1C11.59 13.1 11.25 13.44 11.25 13.85Z' fill='%236B46FE'/%3e%3c/svg%3e"
          alt="Help Icon"
        />

        <div>
          <div
            class="pera-wallet-connect-modal-pending-message--try-again-view__resolving-anchor__title-wrapper">
            <h1
              class="pera-wallet-connect-modal-pending-message--try-again-view__resolving-anchor__title">
                Resolving WalletConnect issues
            </h1>

            <img src="data:image/svg+xml,%3csvg width='16' height='16' viewBox='0 0 16 16' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath fill-rule='evenodd' clip-rule='evenodd' d='M11.3287 10.0983C10.9574 10.0983 10.6564 9.79734 10.6564 9.42604L10.6564 6.29525L5.14866 11.803C4.88611 12.0655 4.46044 12.0655 4.19789 11.803C3.93534 11.5404 3.93534 11.1147 4.19789 10.8522L9.70561 5.34447L6.57482 5.34447C6.20352 5.34447 5.90252 5.04347 5.90252 4.67218C5.90252 4.30088 6.20352 3.99988 6.57482 3.99988L11.3287 3.99988C11.507 3.99988 11.678 4.07071 11.8041 4.19679C11.9301 4.32287 12.001 4.49387 12.001 4.67218L12.001 9.42604C12.001 9.79734 11.7 10.0983 11.3287 10.0983Z' fill='%239D9DAE'/%3e%3c/svg%3e" alt="Send Icon"/>
          </div>

          <p
            class="pera-wallet-connect-modal-pending-message--try-again-view__resolving-anchor__description">
            Unfortunately there are several known issues related to WalletConnect that our team is working on. Some of these issues are related to the WalletConnect JavaScript implementation on the dApp ...
          </p>
        </div>
      </a>

      <button id="pera-wallet-connect-modal-pending-message-try-again-button" class="pera-wallet-connect-button pera-wallet-connect-modal-pending-message--try-again-view__button">
        Close & Try Again
      </button>
    </div>
  </div>
  `,tr=class extends HTMLElement{constructor(){if(super(),this.attachShadow({mode:"open"}),this.shadowRoot){const J=document.createElement("style");J.textContent=En,this.shadowRoot.append(yn.content.cloneNode(!0),J)}}connectedCallback(){var J;((J=this.shadowRoot)===null||J===void 0?void 0:J.getElementById("pera-wallet-connect-modal-pending-message-cancel-button"))?.addEventListener("click",()=>{this.onClose()}),this.addAudioForConnection(),this.renderLottieAnimation(),setTimeout(()=>{var ct;if(yn.innerHTML=Ji,this.shadowRoot){const bt=document.createElement("style");bt.textContent=En,this.shadowRoot.innerHTML="",this.shadowRoot.append(yn.content.cloneNode(!0),bt),((ct=this.shadowRoot)===null||ct===void 0?void 0:ct.getElementById("pera-wallet-connect-modal-pending-message-try-again-button"))?.addEventListener("click",()=>{this.onClose()})}},3e4)}onClose(){_n(Sn)}addAudioForConnection(){var J;if(this.getAttribute("should-use-sound")==="true"&&qi()){const ct=(J=this.shadowRoot)===null||J===void 0?void 0:J.getElementById("pera-wallet-connect-modal-pending-message-audio-wrapper"),bt=document.createElement("audio");bt.src="https://s3.amazonaws.com/wc.perawallet.app/audio.mp3",bt.autoplay=!0,bt.loop=!0,ct?.appendChild(bt)}}renderLottieAnimation(){var J;const ct=(J=this.shadowRoot)===null||J===void 0?void 0:J.getElementById("pera-wallet-connect-modal-pending-message-animation-wrapper");ct&&Xn.default.loadAnimation({container:ct,renderer:"svg",loop:!0,autoplay:!0,path:"https://s3.amazonaws.com/wc.perawallet.app/static/pera-loader-animation.json"})}},di=`.pera-wallet-sign-txn-toast {
  --pera-wallet-sign-txn-toast-width: 422px;
  --pera-wallet-sign-txn-toast-height: 134px;
  --pera-wallet-sign-txn-toast-font-family: "Inter", sans-serif;
  position: fixed;
  bottom: 28px;
  right: 35px;
  z-index: 11;
  overflow: hidden;
  width: var(--pera-wallet-sign-txn-toast-width);
  height: var(--pera-wallet-sign-txn-toast-height);
  background: #edeffb;
  border-radius: 8px;
  animation: 0.2s PeraWalletSignTxnToastSlideIn ease-out;
}
.pera-wallet-sign-txn-toast * {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  font-family: var(--pera-wallet-sign-txn-toast-font-family);
  font-smooth: antialiased;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}
.pera-wallet-sign-txn-toast ul,
.pera-wallet-sign-txn-toast ol,
.pera-wallet-sign-txn-toast li {
  list-style-type: none;
}

.pera-wallet-sign-txn-toast__header__close-button {
  position: absolute;
  top: 10px;
  right: 10px;
  width: 20px;
  height: 20px;
  margin: 0;
  padding: 0;
  background: transparent;
  border: none;
  cursor: pointer;
}

.pera-wallet-sign-txn-toast__content__lottie-animation {
  position: absolute;
  top: -75px;
  left: -100px;
  width: 368px;
  height: 368px;
}

.pera-wallet-sign-txn-toast__content__description {
  position: absolute;
  top: 40px;
  right: 48px;
  max-width: 197px;
  color: #3c3c49;
  font-size: 14px;
  line-height: 22px;
  letter-spacing: -0.1px;
}

@media (max-width: 767px) {
  .pera-wallet-sign-txn-toast {
    display: none;
  }
}
@keyframes PeraWalletSignTxnToastSlideIn {
  0% {
    bottom: 12px;
    opacity: 0;
  }
  100% {
    bottom: 26px;
    opacity: 1;
  }
}`;Ae(di);var ci=document.createElement("template");ci.innerHTML=`
  <div class="pera-wallet-sign-txn-toast">
    <div class="pera-wallet-sign-txn-toast__header">
      <button
        id="pera-wallet-sign-txn-toast-close-button"
        class="pera-wallet-sign-txn-toast__header__close-button">
        <img src="data:image/svg+xml,%3csvg width='20' height='20' viewBox='0 0 20 20' fill='none' xmlns='http://www.w3.org/2000/svg'%3e%3cpath d='M14.4107 4.41074L9.41074 9.41074L10.5893 10.5893L15.5893 5.58926L14.4107 4.41074ZM9.41074 9.41074L4.41074 14.4107L5.58926 15.5893L10.5893 10.5893L9.41074 9.41074ZM15.5893 14.4107L10.5893 9.41074L9.41074 10.5893L14.4107 15.5893L15.5893 14.4107ZM10.5893 9.41074L5.58926 4.41074L4.41074 5.58926L9.41074 10.5893L10.5893 9.41074Z' fill='%239099BD'/%3e%3c/svg%3e" />
      </button>
    </div>
    <div class="pera-wallet-sign-txn-toast__content">
      <div id="pera-wallet-sign-txn-toast-lottie-animation" style="width:368;height:368" class="pera-wallet-sign-txn-toast__content__lottie-animation"></div>
      <p class="pera-wallet-sign-txn-toast__content__description">
        Please launch <b>Pera Wallet</b> on your iOS or Android device to sign this transaction.
      </p>
    </div>
  </div>
`;var er=class extends HTMLElement{constructor(){if(super(),this.attachShadow({mode:"open"}),this.shadowRoot){const J=document.createElement("style");J.textContent=di,this.shadowRoot.append(ci.content.cloneNode(!0),J),this.shadowRoot.getElementById("pera-wallet-sign-txn-toast-close-button")?.addEventListener("click",()=>{_n(Ni)}),this.renderLottieAnimation()}}renderLottieAnimation(){var J;const ct=(J=this.shadowRoot)===null||J===void 0?void 0:J.getElementById("pera-wallet-sign-txn-toast-lottie-animation");ct&&Xn.default.loadAnimation({container:ct,renderer:"svg",loop:!0,autoplay:!0,path:"https://s3.amazonaws.com/wc.perawallet.app/static/sign-toast-animation.json"})}},fi=`@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap");
.pera-wallet-modal {
  --pera-wallet-modal-font-family: "Inter", sans-serif;
  --pera-wallet-modal-compact-width: 380px;
  --pera-wallet-modal-compact-height: 396px;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  position: fixed;
  top: 0;
  right: 0;
  left: 0;
  bottom: 0;
  z-index: 999999;
  width: 100vw;
  height: 100vh;
  background-color: rgba(0, 0, 0, 0.7);
}
.pera-wallet-modal--select-account .pera-wallet-modal__body {
  width: 480px;
  height: 578px;
  background-color: #ffffff;
}
.pera-wallet-modal--mobile .pera-wallet-modal__body {
  position: absolute;
  top: unset;
  bottom: 0;
  left: 0;
  width: 100%;
  max-width: unset;
  padding: 20px;
  background-color: #ffffff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.02), 0 4px 12px rgba(0, 0, 0, 0.03);
  border-radius: 20px 20px 0px 0px;
  animation: 0.3s PeraWalletConnectMobileSlideIn ease-out;
  overflow-y: auto;
  transform: unset;
}
.pera-wallet-modal--mobile .pera-wallet-modal__body::before {
  background-image: unset;
}
.pera-wallet-modal--compact:not(.pera-wallet-modal--mobile) .pera-wallet-modal__body {
  width: var(--pera-wallet-modal-compact-width);
  height: var(--pera-wallet-modal-compact-height);
  padding: 0;
}
.pera-wallet-modal * {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  font-family: var(--pera-wallet-modal-font-family);
  font-smooth: antialiased;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}
.pera-wallet-modal ul,
.pera-wallet-modal ol,
.pera-wallet-modal li {
  list-style-type: none;
}

.pera-wallet-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: auto;
  height: 48px;
  padding: 14px;
  border: none;
  border-radius: 12px;
  outline: none;
  cursor: pointer;
  font-family: var(--pera-wallet-modal-font-family);
  font-size: 14px;
}

.pera-wallet-modal__logo img {
  display: block;
  width: 32px;
}

.pera-wallet-modal__body {
  position: relative;
  top: 50%;
  left: 50%;
  width: 700px;
  max-width: calc(100vw - 80px);
  padding: 28px;
  background-color: #f3f3f7;
  box-shadow: 1px 2px 2px rgba(0, 0, 0, 0.08);
  border-radius: 24px;
  animation: 0.3s PeraWalletConnectSlideIn ease-out;
  transform: translate(-50%, -50%);
}
.pera-wallet-modal__body::before {
  --background-line: #1e0972 0 1.2px, transparent 0 calc(100% - 1.2px), #1e0972;
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: -1;
  content: "";
  background-image: linear-gradient(var(--background-line)), linear-gradient(90deg, var(--background-line));
  background-size: 116px 116px;
  mix-blend-mode: overlay;
  border-radius: 24px;
  opacity: 0.8;
  pointer-events: none;
}

@media (max-width: 767px) {
  .pera-wallet-modal--desktop .pera-wallet-modal__body {
    width: 100%;
    max-width: calc(100vw - 32px);
    padding: 24px;
  }
}
@keyframes PeraWalletConnectSlideIn {
  0% {
    opacity: 0;
    transform: translate(-50%, calc(-50% + 24px));
  }
  100% {
    opacity: 1;
    transform: translate(-50%, -50%);
  }
}
@keyframes PeraWalletConnectMobileSlideIn {
  0% {
    bottom: -30%;
    opacity: 0;
  }
  100% {
    bottom: 0;
    opacity: 1;
  }
}
.pera-wallet-sign-txn-modal.pera-wallet-modal .pera-wallet-modal__body {
  width: 480px;
  height: 578px;
  background-color: #ffffff;
  background-image: unset;
  padding: 0;
}
.pera-wallet-sign-txn-modal.pera-wallet-modal .pera-wallet-modal__body .pera-wallet-sign-txn-modal__body__content {
  width: 100%;
  height: 100%;
}
.pera-wallet-sign-txn-modal.pera-wallet-modal .pera-wallet-modal__body #pera-wallet-iframe {
  width: 100%;
  height: 100%;
  border-radius: 16px;
  margin: 0 auto;
  border: none;
}

.pera-wallet-sign-txn-modal--compact.pera-wallet-modal .pera-wallet-modal__body {
  width: var(--pera-wallet-modal-compact-width);
  height: var(--pera-wallet-modal-compact-height);
}`;Ae(fi);var ui=document.createElement("template");ui.innerHTML=`
  <div id="pera-wallet-sign-txn-modal" class="${pn} pera-wallet-sign-txn-modal">
    <div class="pera-wallet-modal__body">
      <pera-wallet-modal-header modal-id="${Di}"></pera-wallet-modal-header/>

      <div class="pera-wallet-sign-txn-modal__body__content" />
    </div>
  </div>
`;var nr=class extends HTMLElement{constructor(){if(super(),this.attachShadow({mode:"open"}),this.shadowRoot){const J=document.createElement("style");J.textContent=fi,this.shadowRoot.append(ui.content.cloneNode(!0),J),this.getAttribute("compact-mode")==="true"&&this.shadowRoot.getElementById("pera-wallet-sign-txn-modal")?.classList.add("pera-wallet-sign-txn-modal--compact")}}};function Mn(){const J=.01*window.innerHeight;document.documentElement.style.setProperty("--pera-wallet-vh",`${J}px`)}function Pe(J,ct){window.customElements.get(J)||window.customElements.define(J,ct)}document.readyState==="complete"||document.readyState==="interactive"?Mn():window.addEventListener("DOMContentLoaded",()=>{Mn()}),window.addEventListener("resize",()=>{Mn()}),Pe("pera-wallet-connect-modal",Yi),Pe("pera-wallet-modal-desktop-mode",Ui),Pe("pera-wallet-modal-header",Gi),Pe("pera-wallet-modal-touch-screen-mode",Xi),Pe("pera-wallet-redirect-modal",Qi),Pe("pera-wallet-connect-modal-information-section",Ki),Pe("pera-wallet-connect-modal-pending-message-section",tr),Pe("pera-wallet-sign-txn-toast",er),Pe("pera-wallet-sign-txn-modal",nr),Pe("pera-wallet-download-qr-code",$i);
