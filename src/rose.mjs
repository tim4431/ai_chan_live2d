// The two wings sit behind the hair, each with its own shoulder pivot.
// Draw the character's right wing once in the base portrait's coordinates.
export function wings({add,grad,path}) {
  const web=grad('web',[['#9784bf'],['#b7a5d7'],['#e2d5f3'],['#f6eaff']])
  const pearl=grad('pearl',[['#fffaff'],['#f1eafb'],['#c2b3e2'],['#fffaff']])
  const edge=grad('edge',[['#fdf9ff'],['#fffaff'],['#d9cbed'],['#b4a4d0']])
  const ink='#382446', seam='#85709f'
  const outline='M38 881 C47 690 113 547 192 484 L188 479 Q222 439 270 445 Q232 455 222 492 L227 500 L223 507 C244 617 289 669 397 670 L411 832 Q305 702 236 785 C223 730 158 738 140 798 C124 737 62 778 38 881Z'
  const skin=path(outline,web,ink,3.4)+
    // Cast shadows and reflected light between the fingers of the wing.
    path('M43 841 Q74 632 205 493 Q154 640 140 793 Q131 755 112 758 Q117 665 150 591 Q87 654 43 841Z','#6b529b3b')+
    path('M53 807 Q98 669 147 620 Q124 687 123 761 Q98 740 53 807Z','#fff2ff4d')+
    path('M140 790 Q147 629 209 493 Q187 594 175 674 L177 637 Q152 714 140 790Z','#66518e52')+
    path('M149 766 Q179 643 200 622 Q214 685 228 762 Q192 717 149 766Z','#fffaff40')+
    path('M213 498 Q255 628 313 668 L378 683 L334 735 Q266 696 237 780 Q233 652 213 498Z','#7257985c')+
    path('M238 763 Q233 670 236 640 Q249 710 278 720 Q248 731 238 763Z','#fcf5ff57')+
    path('M60 818 Q112 723 140 795 Q164 737 209 752 Q160 730 140 787 Q114 715 60 818Z','#fffaff91')
  const spars=path('M206 491 C141 574 58 665 38 881 C47 690 113 547 192 484Z',edge,seam,1.8)+
    path('M50 776 Q86 576 196 486 Q83 602 50 776Z','#fffdff')+
    path('M201 491 C156 583 138 703 140 798 C151 687 171 587 216 498Z',pearl,seam,1.45)+
    path('M205 498 Q159 591 146 721 Q162 563 205 498Z','#fffaff')+
    path('M211 495 Q198 641 236 785 Q216 620 221 499Z',pearl,seam,1.45)+
    path('M212 523 Q203 609 227 730 Q207 606 212 523Z','#fffaff')+
    path('M215 497 Q233 605 261 635 L262 650 L272 647 Q305 694 393 692 L397 670 C289 669 244 617 223 507Z',edge,seam,1.8)+
    path('M222 508 Q256 651 345 665 Q258 661 222 508Z','#fffaff')
  const claw=path('M181 504 L192 484 L188 479 Q222 439 270 445 Q232 455 222 492 L227 500 L223 507 L223 531 L215 516 L211 528 L205 513 L189 529 L196 505Z',pearl)+
    path('M192 484 Q206 480 222 492 L227 500 L216 497 Q201 491 192 484Z','#a897c9a6')+
    path('M191 478 Q224 444 260 446 Q223 455 210 481Z','#fffaff')+
    path('M193 485 Q211 480 222 492 M222 493 L227 500 L223 507','none',seam,1.4)+
    path('M196 501 L208 492 L218 501 L210 512Z','#fffaff')+
    path('M208 494 L216 501 L210 509Z','#c3afe2')+
    path(outline,'none',ink,3)
  // Keep the tips below the flyaway curls while the head rolls.
  const wing=`<g transform="matrix(1 0 .065 .89 -57 96)">${skin+spars+claw}</g>`
  add('WingR',wing)
  add('WingL',`<g transform="translate(1254 0) scale(-1 1)">${wing}</g>`)
}

// Upper incisors follow the arched lip. The two tapered canines emerge
// separately through the animated MouthOpen mask.
export function teeth({add,grad,path}) {
  const enamel=grad('enamel',[['#c9afcc'],['#fff7fb'],['#ffffff']])
  const fang=path('M612 717 Q614 724 619 726.5 Q620 723 622 716Z',enamel)+
    path('M612 717 Q614 724 619 726.5 Q616 723 616 718Z','#cfbbd6')
  add('MouthFangs',fang+`<g transform="translate(1278 0) scale(-1 1)">${fang}</g>`,true)
  add('MouthTeeth',path('M606 716 Q639 706 672 716 L666 721 Q639 715 612 721Z',enamel)+
    path('M612 719 Q639 710 666 719 Q639 713 612 719Z','#d5bdcf'),true)
}
