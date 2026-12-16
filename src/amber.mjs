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

  // The close-up on the design sheet has a nearly straight upper lid,
  // a narrow dark oval and a peach-to-ivory pool of light at the lower rim.
  const sclera = grad('pearl', [['#896c67'],['#c5b3b0'],['#eee6e3'],['#fffefd'],['#fffaf6']])
  const amber = grad('amber', [['#201316'],['#352021'],['#57302a'],['#7d3c29'],['#de723d'],['#ffb762'],['#ffedb5']])
  const honey = grad('honey', [['#b84a27'],['#ef8548'],['#ffb873'],['#fff2bc']])
  const ink = grad('cocoa', [['#150f12'],['#251718'],['#331c19'],['#88402c']])
  const pupil = grad('seed', [['#110c0c'],['#1e1011'],['#381510']])
  const sunset = grad('sunset', [['#fffadc'],['#ffe3a6',.8],['#ffd493',0]], true)

  for (const side of ['R','L']) {
    const right = side === 'R'
    const part = (id, shape) => add(id+side, right ? shape :
      '<g transform="translate(1274 -2) scale(-1 1)">'+shape+'</g>')
    part('Brow',path('M437 493 C476 476 521 489 567 508 C519 495 478 481 437 493Z','#753b2b')+
      path('M460 486 Q491 482 544 499 Q497 487 460 486Z','#c36d38')+
      path('M503 490 L557 502','none','#9e532f',1.3))
    part('Sclera',path('M451 584 C481 574 551 570 584 600 C574 627 555 639 524 639 C488 639 464 618 451 584Z',sclera))
    const radius = normal ? 38.6 : 42.2
    const ring = oval(531,598,radius,46.8,'#331d1a') + oval(531,598,radius-2,45,amber)
    const fire = path('M497 609 Q498 596 508 599 L518 604 L532 608 L546 603 Q561 594 565 610 Q562 634 532 642 Q503 635 497 609Z',honey)+
      path('M501 610 L511 605 L523 613 L513 621Z M558 604 L548 606 L536 612 L556 624Z','#ffb46396')+
      path('M515 589 Q547 578 548 605 L541 615 Q534 622 520 611 Q513 603 515 589Z','#7d2a194f')+
      path('M516 600 Q520 623 539 614 Q521 629 516 600Z','#ffcc7487')+
      oval(532,636,35,21,sunset)+
      path('M503 632 Q520 611 549 627 L561 635 L550 641 Q526 647 503 632Z','#ffdc94')+
      path('M511 635 Q530 620 553 633 L543 643 L523 643Z','#fff3c8')
    const facets = path('M498 583 Q508 566 525 573 L515 593 L502 595Z M540 574 L557 578 L563 594 L544 590Z','#c385673d')+
      path('M497 594 Q525 565 566 589 Q539 558 497 579Z','#180f1373')+
      path('M507 595 L511 582 M550 593 L548 587 M504 615 L511 611 M541 615 L548 625 M552 611 L558 616','none','#ffd39d6b',1.2)
    part('Iris',ring+fire+facets)
    const r = normal ? 6.65 : 7.85
    part('Glimmer',oval(531,603,r+1.3,12.6,'#7d321ec9')+
      oval(531,602,r,11.15,pupil)+oval(531,599.5,r*.3,3.35,'#cc8f649c'))
    // Tiny reflections stay attached to the cornea while the pupil dilates.
    const shine = right ? 502 : 560
    part('Reflection',oval(shine,610,4.65,2.9,'#fffdf5')+
      oval(shine,610,6.45,4.2,'#ffecd153')+
      oval(right?510:552,586,5.6,1.75,'#fff7efc7')+
      oval(right?539:523,582,2.25,2.45,'#fffdfbe6')+
      path('M559 614 l2.3 1.3 -2 2.3 -2.4 -1.4Z','#ffede5cf'))
    part('Lash',
      path('M448 577 Q486 548 536 564 Q566 572 582 598 C539 558 482 576 448 577Z','#b454323f')+
      path('M449 558 C482 548 546 542 581 582 C548 545 488 554 449 558Z','#ab5838a5')+
      path('M426 570 Q445 577 465 568 Q455 566 450 558 Q467 568 485 562 Q479 558 479 551 Q485 562 502 561 L504 551 Q505 560 516 562 C545 563 571 578 589 604 C559 580 519 573 480 584 L457 593 Q462 606 473 618 Q457 608 446 588 L434 586 L443 582Z',ink)+
      path('M443 581 Q493 550 553 574 C518 564 479 570 453 585Z','#80503976')+
      path('M453 581 Q508 554 560 580 Q503 557 453 586Z','#472824')+
      path('M443 578 Q505 549 556 575 Q504 553 443 578Z','#170d10')+
      path('M454 589 C498 569 552 575 586 600 C552 580 495 573 457 594Z','#1c1214')+
      path('M436 584 l-6 -5 17 6 M531 564 Q566 570 581 590 Q561 571 531 564Z','#522e27')+
      path('M471 574 l7 -2 M500 567 l6 0 M511 567 l2 0','none','#da977888',1.7))
    part('Waterline',
      path('M461 609 Q482 635 508 636 C494 638 471 625 461 609Z','#ce7353ad')+
      path('M489 632 Q516 644 563 631 Q529 645 489 632Z','#7c402a')+
      path('M475 624 l-5 2 3 -4 M486 631 l-5 3 2 -5 M499 636 l-4 5 1 -5 M511 638 l-2 5 0 -6 M532 638 l1 4 -3 -4 M551 635 l2 4 -4 -4','#9b523a')+
      path('M516 638 L526 638','none','#fbd6ab',1.22))
  }
}
