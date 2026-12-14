// Place each eye, brow and mouth independently using the drawing's landmarks.
export function align(model, id, place) {
  if (id.startsWith('Mouth') || id.startsWith('Lip')) return place(639, 722, ...model.mouth)
  if (id === 'Blush') return place(637, 664, ...model.cheeks)
  if (['HeadBody', 'Drop', 'TopLock', 'Bodice'].includes(id)) return [1,0,0,1,0,0]
  const eye = id.endsWith('R') ? 0 : 1
  const u = eye ? 743 : 531
  if (id.startsWith('Brow')) return place(u, 493 - 2*eye, ...model.brows[eye], ...model.browScale)
  const [sx,sy,tilt] = model.eyeScale
  return place(u, 606 - 2*eye, ...model.eyes[eye], sx, sy, eye ? -tilt : tilt)
}

export function portrait(model, normal, {add, crop, grad, path, oval}) {
  // Keep the swept curl attached. Place a small backing strip under the fringe
  // of the movable tassel, matching the pale ribbon and the hair beneath it.
  const y = model.lockRoot
  const patch = normal
      ? 'M861 467 H885 L894 556 Q874 562 852 556Z'
      : 'M1072 812 H1117 L1140 958 Q1100 970 1064 958Z'
  const cut = normal
      ? 'M858 462 Q870 468 886 462 L896 554 Q871 563 851 554Z'
      : 'M1070 792 Q1095 800 1118 792 L1143 958 Q1100 971 1061 959Z'
  const fill = grad('ribbonFill', [['#faf0dd'],['#fff8ed'],['#fcf4e9'],['#dc8055'],['#cb6842'],['#b4512e']])
  add('HeadBody',crop('M0 '+y+' H1254 V1254 H0Z','body')+path(patch,fill))
  if (normal) add('Bodice',crop('M444 605 H832 V804 H444Z','bodice'))
  add('TopLock',crop('M0 0 H1254 V'+(y+3)+' H0Z','flyaway'))
  add('Drop',crop(cut,'pendant'))
  const warm = grad('cheek', [['#ee6d4b',.5],['#f98762',.26],['#ff9980',0]],true)
  add('Blush',oval(517,664,75,37,warm)+oval(757,664,75,37,warm),true)

  // Elongated lids, an umber limbal ring and a single small off-axis catchlight.
  const sclera = grad('pearl', [['#946f67'],['#cfbbc0'],['#eee0db'],['#fff8f2'],['#fffef8']])
  const iris = grad('amber', [['#190f13'],['#2b191b'],['#4c2521'],['#713622'],['#ad5730'],['#df8942'],['#f3ba70']])
  const warmArc = grad('sun', [['#ffc975',.84],['#f3a357',.55],['#e7944e',0]],true)
  const ink = grad('cocoa', [['#2c1918'],['#201317'],['#45211c'],['#955239']])
  const pupil = grad('seed', [['#1b0e14'],['#291215'],['#4f2419']])
  for (const side of ['R','L']) {
    const right = side === 'R'
    const part = (id, shape) => add(id+side, right ? shape :
      '<g transform="translate(1274 -2) scale(-1 1)">'+shape+'</g>')
    part('Brow',path('M444 516 C467 493 522 486 563 499 C527 494 480 496 444 516Z','#924421be')+
      path('M478 500 Q518 489 560 498','none','#9a4e2d',1.15))
    part('Sclera',path('M450 593 C483 566 550 568 583 601 C573 628 553 639 523 640 C484 641 465 627 450 593Z',sclera))
    const radius = normal ? 37.8 : 44.3
    let striae = ''
    for(let i=0;i<21;i++) {
      const angle=-76+7.6*i
      const depth=622+Math.sin(i*2.2)*3
      striae += '<g transform="rotate('+angle+' 531 601)">'+
        path('M530 633 L531 '+depth+' L533 633Z',i%2?'#ffc07a28':'#8a381447')+'</g>'
    }
    part('Iris',oval(531,597,radius,49,'#40201b')+
        oval(531,597,radius-1.7,47,iris)+striae+
        oval(531,635,radius-3,22,warmArc)+
        path('M503 626 Q530 612 558 627 Q528 617 503 626Z','#ffca7945')+
        path('M510 634 Q531 625 552 634 Q532 639 510 634Z','#ffdd9069')+
        path('M505 609 l5 -2 M511 623 l4 -3 M549 618 l5 3 M553 609 l3 1','none','#f4b96f96',1.3)+
        oval(510,594,9,3.5,'#c16f4e30')+oval(552,591,7,4,'#fa9d662a'))
    part('Glimmer',oval(531,601,normal?12.5:14.0,normal?19:18,'#301719')+
        oval(531,602,normal?10.8:12.1,normal?17.9:16.5,pupil)+
        path('M524 615 Q531 621 538 615 Q530 624 524 615Z','#b3633a6e'))
    const glint = right ? 514 : 548
    part('Reflection',oval(glint,594,normal?4.1:4.7,normal?5.3:4.9,'#fff4e8ea')+
        oval(right?553:509,618,2.45,1.4,'#ffe3abbe'))
    part('Lash',path('M415 575 Q438 583 465 572 Q451 568 445 557 Q461 568 489 564 Q480 560 476 551 Q489 562 509 563 C551 565 571 583 588 604 C552 577 490 576 456 598 Q461 616 473 625 Q453 614 444 599 Q431 601 423 597 Q433 598 442 590 Q425 587 415 575Z',ink)+
      path('M446 587 Q503 550 570 585 Q507 560 446 587Z','#bd714868')+
      path('M450 593 Q507 554 586 603 Q520 565 456 599Z','#241415')+
      path('M488 569 Q502 565 511 568 L500 569Z M524 569 L534 571 L529 573Z','#ad6f4e84')+
      path('M466 559 Q524 537 579 573 Q527 541 466 559Z','#ba6a4cb0'))
    part('Waterline',path('M467 623 Q492 645 558 635 Q525 644 493 638 L488 643 L488 637 L479 633 L473 636 L475 631Z','#a95739')+
      path('M506 640 l-4 4 M485 636 l-4 3','none','#a55c3b',1)+oval(541,640,5,1.1,'#fffbf9'))
  }
}
