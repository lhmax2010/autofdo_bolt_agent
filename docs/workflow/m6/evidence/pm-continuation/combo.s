.syntax unified
.thumb
.macro function name
.section .text.\name,"ax",%progbits
.globl \name
.type \name,%function
.thumb_func
\name:
  bx lr
.size \name, .-\name
.endm
function _start
function D
function C
function B
function L1
function A
.cg_profile D, C, 1000
.cg_profile C, B, 800
.cg_profile B, A, 600
.cg_profile A, L1, 20
