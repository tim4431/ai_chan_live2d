// Texture primitives in the 1254px character coordinate system. Each group is
// a separate Cubism drawable. The moving sclera masks its iris at render time.
import {align,portrait} from './amber.mjs'
import {wings,teeth} from './rose.mjs'
import {existsSync,readFileSync,writeFileSync} from 'node:fs'
import {parseArgs} from 'node:util'
const {values: opts}=parseArgs({options:{
  character:{type:'string'}, variant:{type:'string'},
  classic:{type:'boolean'},stage:{type:'boolean'},speech:{type:'boolean'},dragon:{type:'boolean'}
}})
if([opts.classic,opts.stage,opts.speech,opts.dragon,opts.variant].filter(Boolean).length>1)
  throw new Error('Select just one variant')
const character=opts.character??'gpt'
const variant=opts.variant??(opts.stage?'chibi':opts.classic||opts.character?'normal':null)
if(!/^[a-z0-9_-]+$/.test(character) || (variant && !['normal','chibi','rose'].includes(variant)))
  throw new Error('Expected --character ID --variant normal|chibi|rose')
if(opts.character && (opts.speech||opts.dragon)) throw new Error('Legacy GPT models have no --character')
const folder=variant ? `characters/${character}/${variant}/art` : null
if(folder && !JSON.parse(readFileSync(`characters/${character}/character.json`)).models[variant])
  throw new Error('Unknown character variant')
const rig=folder && existsSync(folder+'/rig.json') ? JSON.parse(readFileSync(folder+'/rig.json')) : null
const amber=rig?.style==='amber'
const rose=variant==='rose'
const classic=variant==='normal'||rose
const stage=Boolean(variant)
const speech=stage || process.argv.includes('--speech')
const dragon=speech || process.argv.includes('--dragon')
const picture=readFileSync(folder ? `${folder}/base.png` : 'characters/gpt/chibi/art/base.png').toString('base64')
const defs=[`<image id="source" width="1254" height="1254" xlink:href="data:image/png;base64,${picture}"/>`]
const groups=[]
const path=(d,c,stroke='none',sw=1)=>`<path d="${d}" fill="${c}" stroke="${stroke}" stroke-width="${sw}"/>`
const oval=(cx,cy,rx,ry,fill)=>`<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="${fill}"/>`
// Register the existing facial controls to the smaller, longer face. The rig
// reads the same matrices, so editing a placement also moves its pivot.
function register(id){
  const side=id.endsWith('R')?1:-1
  function place(x,y,cx,cy,sx,sy,slant=0){
    return [sx,slant,0,sy,cx-sx*x,cy-sy*y-slant*x]
  }
  if(amber) return align(rig,id,place)
  if(/^(Mouth|Lip)/.test(id)) return place(639,722,634,510,.744,rose ? .73 : .644)
  if(/^(Blush|Scales)/.test(id)) return place(637,664,631,462,.66,.57)
  if(/^(HeadBody|Drop|TopLock|Bodice|Wing)/.test(id)) return [1,0,0,1,0,0]
  const x=637-side*106, cx=631-side*70
  const dy=side===1?0:-2
  if(id.startsWith('Brow')) return place(x,493+dy,cx,365,.66,.60)
  return place(x,606+dy,cx,424,.656,.48,.057*side)
}
function add(id,body,off=false){
  const transform=amber ? 'translate('+rig.frame.slice(0,2).join(' ')+') scale('+rig.frame[2]+')'
    : classic?'translate(-13 17) scale(.816)':'translate(19.72 39.44) scale(.766)'
  if(classic||amber) body=`<g transform="matrix(${register(id).join(' ')})">${body}</g>`
  groups.push(`<g id="${id}" transform="${transform}" ${off?'display="none"':''}>${body}</g>`)
}
function crop(d,id){
  defs.push(`<clipPath id="cut${id}">${path(d,'white')}</clipPath>`)
  return `<g clip-path="url(#cut${id})"><use xlink:href="#source"/></g>`
}
function grad(id,colors,radial=false){
  const type=radial?'radialGradient':'linearGradient'
  defs.push(`<${type} id="${id}" ${radial?'':'x2="0" y2="1"'}>${colors.map(([c,a=1],i)=>`<stop offset="${i/(colors.length-1)}" stop-color="${c}" stop-opacity="${a}"/>`).join('')}</${type}>`)
  return 'url(#'+id+')'
}
const pink=grad('pink',[['#ff8390',.52],['#ff9fa9',.24],['#ffb7c1',0]],true)
const silk=grad('silk',[['#bcb1d8'],['#cbbce3'],['#c9bddf']])
const white=grad('white',[['#a294b4'],['#e4ddec'],['#fffbff'],['#fffaff'],['#ffeff3']])
const jewel=grad('jewel',[['#231638'],['#39265d'],['#7950a5'],['#bd8ee3'],['#eed1ff'],['#fff5fb']])
const lower=grad('lower',[['#fff7fa',.84],['#eedcff',.54],['#ffeaff',0]],true)
const amethyst=grad('amethyst',classic
  ? [['#342347'],['#665383'],['#9988bb'],['#b8a7d6'],['#e2d5f7'],['#fff6ff']]
  : [['#211737'],['#37275b'],['#6d559e'],['#ad87d9'],['#e2c5fc'],['#fff6ff']])
const halo=grad('halo',[['#fff5c9',.56],['#fff3d8',.22],['#ffdcfd',0]],true)
const dawn=grad('dawn',[['#fffdf9',.94],['#fbe5ff',.56],['#e3bdff',0]],true)
const lashes=grad('lashes',[['#371636'],['#3f193b'],['#642744'],['#bf7076']])
const pupil=grad('pupil',[['#1d1132'],['#30194b'],['#632f79',.9]])
const lip=grad('lip',[['#6b2843'],['#a23e5a'],['#e37787']])
const tongue=grad('tongue',[['#ff8797'],['#ffb09e']])
if(amber){
  portrait(rig,classic,{add,crop,grad,path,oval})
}else{
if(classic){
  if(rose) wings({add,grad,path})
  const base='M0 1254 V0 H533 V115 H718 V0 H1254 V1254Z'
  const strand=grad('ivory',[['#f7f1ff'],['#e3d6f5'],['#ece5fc']])
  const tassel='M821 492 H843 L869 545 V566 H855 L856 586 H807 L810 542Z'
  add('HeadBody',crop(base,'HeadBody')+path(tassel,strand))
  add('Bodice',crop('M401 700 H859 V1066 H401Z','bodice'))
  add('TopLock',crop('M533 0 H718 V118 H533Z','top'))
  add('Drop',crop('M827 492 L840 492 L864 543 L867 561 L852 565 L853 584 H811 L815 536Z','drop'))
}else{
const base='M0 1254 V710 L216 710 L216 478 L236 452 V16 L515 17 L515 135 L735 135 L735 17 L1031 16 L1080 560 L1179 661 L1254 962 V1254Z'
add('HeadBody',crop(base,'HeadBody')+
  path('M892 707 L908 690 L909 675 L929 675 L940 692 L951 819 L889 819Z',silk))
add('TopLock',crop('M505 0 H747 V126 L684 129 L587 133 L586 141 L531 141Z','top'))
add('Drop',crop('M891 814 L901 688 L902 648 L939 648 L938 685 L952 817 L920 823Z','drop'))
}
add('Blush',oval(520,664,90,42,pink)+oval(752,664,90,42,pink),true)
if(stage){
  // Three small, faceted opal scales set into the cheek under each outer canthus.
  const opal=grad('opal',[['#fff9fc'],['#bdeeff'],['#9c93db'],['#feecff']])
  const facet=(x,y,s)=>`<g transform="translate(${x} ${y}) rotate(-22) scale(${s})">`+
    path('M0 -8 Q4 -4 8 -3 Q7 4 0 9 Q-7 4 -8 -3 Q-4 -4 0 -8Z',opal,'#8f82b7',.9)+
    path('M-7 -3 L0 -6 L0 6Z','#ffffff97')+
    path('M-7 -3 L0 -7 L6 -3','none','#fffffb',1.3)+'</g>'
  const row=facet(480,653,.70)+facet(496,663,.93)+facet(514,668,.56)
  add('Scales',row+`<g transform="translate(1274 -2) scale(-1 1)">${row}</g>`,true)
  grad('ice',[['#171639'],['#282462'],['#4a4eac'],['#5cbfe7'],['#adfcfa'],['#f9fffc']])
  grad('orchid',[['#3b1e4b'],['#692770'],['#994da2'],['#e28bba'],['#ffcbbb'],['#fff9ce']])
}

function eye(side){
  const right=side==='R'
  const part=(name,svg,off=false)=>add(name+side,right?svg:`<g transform="translate(1274 -2) scale(-1 1)">${svg}</g>`,off)
  part('Brow',path('M443 524 C473 501 513 487 551 493 Q562 497 552 499 C520 494 487 500 443 524Z','#8b5683b5')+
    path('M482 504 Q518 488 552 495','none','#745074',1.5))
  part('Sclera',path('M450 593 Q508 545 583 597 Q576 641 522 642 Q467 643 450 593Z',white))
  // Keep the dragon's iris clear underneath the separately animated pupil.
  const iris=dragon
    ? oval(530,601,42,49,'#392353')+oval(530,602,40,47,amethyst)+
      oval(530,629,39,25,dawn)+
      path('M490 606 l6 -2 M493 618 l5 2 M563 616 l6 -2','none','#fff3fead',1.6)+
      oval(517,585,1.8,1.8,'#eadcff66')
    : oval(530,601,42,49,'#422350')+oval(530,602,40,47,jewel)+
    path('M492 602 Q501 619 510 603 L512 617 L524 612 L540 616 L550 605 L559 610 L568 594 Q562 645 530 647 Q498 646 492 602','#edc7ff72')+
    oval(530,596,12,23,'#76439188')+oval(530,601,7.1,15.2,pupil)+oval(530,635,34,18,lower)+
    path('M499 615 l5 6 M508 625 l6 4 M554 625 l5 -5 M542 632 l2 -4','none','#ffebfa',1.7)+
    path('M491 599 Q510 582 531 599 Q549 582 569 595 Q565 556 530 556 Q496 556 491 599','#3519445c')+
    oval(506,602,5,3,'#e0beff8f')+oval(551,601,8,4,'#caa0f678')+
    oval(right?521:539,585,7.4,7.2,'#fffaff')+
    oval(right?515:545,595,2.4,2.4,'#ffffff')+oval(right?556:504,621,4,2.8,'#fffaff')
  part('Iris',iris)
  if(stage){
    for(const [layer,palette] of [['Ice','ice'],['Petal','orchid']]){
      part(layer,oval(530,602,40,47,'url(#'+palette+')')+
        path('M492 607 l6 -2 M496 619 l5 3 M563 616 l6 -2 M555 628 l-3 4','none','#fffbf699',1.8)+
        oval(530,631,28,14,dawn),true)
    }
  }
  part('Lash',path('M413 588 Q432 590 458 577 L438 570 Q457 574 478 567 Q472 565 465 555 Q481 565 500 562 C540 558 571 575 589 601 C555 575 496 571 457 597 Q460 613 472 625 Q454 613 446 597Z',lashes)+
    path('M443 589 Q507 551 572 585 Q520 561 469 581Z','#9862917e')+
    path('M460 564 Q528 531 571 565 Q526 537 460 564Z','#bd6c7aab')+
    path('M458 593 Q517 558 585 599 Q523 566 459 599Z','#31132f')+
    path('M510 566 l10 -1 M528 566 l3 1','none','#dfc7ee91',1.8))
  part('Waterline',path('M474 630 Q497 648 563 635 Q519 647 490 640 l-6 5 2 -6 Q479 636 474 630','#c67b89')+
    path('M498 641 l-4 5 M509 642 l-3 4','none','#b87580',1.25)+oval(548,641,6,1.6,'#fffaff'))
  // Reuse the first portrait's four-point star and small round catchlight.
  const star=classic
    ? oval(531,606,10,20,'#655380')+
      path('M531 585 Q534 601 545 606 Q534 610 531 628 Q528 610 517 606 Q528 601 531 585Z','#fffae8','#fef5ee',.8)
    : oval(531,607,28,31,halo)+
    path('M531 585 q3 18 17 21 q-14 3 -17 22 q-4 -19 -17 -22 q14 -3 17 -21 Z','#fff9e3','#fffdf5',1)+
    (stage?'':oval(532,591,6.2,6.2,'#feffff'))
  const glint=path('M548 598 Q550 609 560 610 Q550 612 548 623 Q546 612 536 610 Q546 609 548 598','#fff6dc')+oval(506,589,2.4,2.4,'#fff7e4')
  part('Glimmer',dragon?star:glint,!dragon)
  if(stage) part('Reflection',oval(classic?526:532,classic?587:591,classic?4.2:6.2,classic?5.4:6.2,'#feffff')+
    oval(right?513:547,595,2.4,2.4,'#fffaffd7')+oval(right?552:508,619,3,1.8,'#fffaffdf'))
}
eye('R')
eye('L')
}
// Fine tapered lip corners, soft tongue, and a small lower-lip glint.
if(speech){
  // MouthOpen is also the Cubism clipping source. The rim is drawn last.
  const opening=rose
    ? 'M605 731 C605 720 620 715 639 715 C658 715 673 720 673 731 C673 744 658 751 639 751 C620 751 605 744 605 731Z'
    : 'M605 725 C605 716 620 715 639 715 C658 715 673 716 673 725 C673 738 656 751 639 751 C622 751 605 738 605 725Z'
  add('MouthOpen',path(opening,lip),true)
  add('MouthTongue',path('M606 748 Q612 730 631 729 Q639 730 647 729 Q666 730 672 748 L672 760 H606Z',tongue)+
    oval(628,735,5,1.6,'#ffdbcb'),true)
  if(rose) teeth({add,grad,path})
  else {
    if(!amber) add('MouthFangs',path('M615 714 Q616 722 620 726 Q624 721 625 714 M653 714 Q654 721 658 726 Q662 722 663 714Z','#fff9fa'),true)
    add('MouthTeeth',path('M606 706 H672 V717 Q639 720 606 717Z','#fff9fa')+
      path('M606 714 Q639 712 672 714 V717 Q639 715 606 717Z','#ead7e6'),true)
  }
  add('MouthRim',path(opening,'none','#873550',2.25),true)
} else add('MouthOpen',path('M606 717 C618 712 624 714 639 714 C653 714 662 712 672 717 C668 739 654 751 639 751 C621 751 610 737 606 717Z',lip,'#843149',2.3)+
  path('M614 732 Q634 719 664 733 Q654 749 639 749 Q623 748 614 732',tongue)+
  path('M610 717 Q639 713 668 717 L664 720 Q638 718 614 721Z','#fff3f2')+
  (dragon?path('M616 719 Q619 724 621 727 Q623 726 625 718 M653 718 Q655 724 657 727 Q660 725 662 719','#fff3f2'):'')+
  oval(628,733,4.2,1.5,'#ffdbcb'),true)
if(amber) {
  // The closed line rests on the same baseline as the speech aperture.
  // Taper both ends symmetrically without baking a smile or frown into it.
  const span = classic ? 29 : 27
  const left = 639 - span, right = 639 + span
  add('MouthLine',path(`M${left} 722 Q${left+4} 720.8 625 720.9 H653 Q${right-4} 720.8 ${right} 722 Q${right-4} 723.2 653 723.1 H625 Q${left+4} 723.2 ${left} 722Z`, '#783e32')+
    path('M629 722 H649','none','#c7826882',1.2))
}else add('MouthLine',dragon
  ? path('M613 719 Q638 726 666 719 Q651 726 639 726 Q628 726 613 719Z','#80334d')+
    path('M614 719 Q637 726 665 719','none','#9f5865',1.3)
  : path('M618 719 Q630 724 640 722 Q651 724 660 719 Q653 726 640 724 Q630 727 618 719Z','#70243e')+
    path('M621 720 L617 718 M657 720 L661 718','none','#9a565d',1.7))
add('LipLight',oval(640,730,8,1.9,'#fffcfd')+oval(640,734,5,1,'#efaaad76'))
const svg=`<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1000" height="1000" stroke-linecap="round" stroke-linejoin="round"><defs>${defs.join('')}</defs>\n${groups.join('\n')}</svg>`
const name=classic?'GPTChan-Classic':stage?'GPTChan-Stage':speech?'GPTChan-Speech':dragon?'GPTChan-Dragon':'GPTChan'
writeFileSync(folder ? `${folder}/layers.svg` : `art/${name}.svg`,svg)
