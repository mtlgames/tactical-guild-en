; engine.asm: the English text engine (docs/re/engine.md). Assembled by tools/engine.py with armips.
; Inputs from engine.py: BLOCK (address of our memory block), files arm9.bin (unpacked), adv.bin (256 advance widths),
; pool.bin (token table and strings; its string offsets already count from BLOCK_POOL's start).
.nds
.arm

NAME_MAX    equ 10          ; letters in a typed name; the save keeps 12 bytes
RESUME      equ 0x02        ; byte that ends a pool string
TOKEN       equ 0x01        ; byte that starts a token: 01 a b, number = (a-26h)*89 + (b-26h)

; name entry object
KB_NAME     equ 0x678       ; the name being typed, 16 bytes
KB_DEFAULT  equ 0x664       ; the name offered, 16 bytes
KB_TYPED    equ 0x638       ; was: key numbers. Now: 0 while the offered name stands, 1 once the player typed
KB_CURSOR   equ 0x650
KB_CELL     equ 0x654       ; selected cell of the 7 x 11 grid
KB_UPPER    equ 0x658       ; was: hiragana page. Now: capitals
KB_REDRAW   equ 0x688
KB_MOVE     equ 0x02092274  ; put the cursors where the object says
CELL_OK     equ 0x47

.open "arm9.bin", "arm9_out.bin", 0x02000000

; the block's end is the new start of the main heap; the module parameters are filled in by engine.py
.org 0x02007E18
    .word   block_end

; --- character reader -------------------------------------------------------------------------------------------------
.org 0x02062FD4
    b       read_char

; --- message box: letters stand at the sum of the widths before them, two per frame ------------------------------------
.org 0x0207D810
    bl      typed_x
.org 0x0207D880
    bl      typed_x
.org 0x0207D8AC
    b       type_more

; --- scenario files: message lines and choice labels are NUL-terminated instead of 22h bytes each; up to 63 fit in RAM --
.org 0x0207F12C
    bl      read_message
    b       0x0207F154
.org 0x0207F824
    bl      read_label
    nop
    nop
    nop
.org 0x0207F85C
    ldrb    r1, [r9]
.org 0x0207F86C
    ldrb    r2, [r9, #1]
.org 0x0207F874
    add     r9, r9, #2

; --- list headings: English is wider or narrower than the kanji, so each starts elsewhere to keep the same middle ---------
.org 0x0206D9D8             ; shop: Count (was B2h)
    mov     r2, #0xB0
.org 0x0206D9F0             ; shop: Own (was D8h)
    mov     r2, #0xDB
.org 0x020728F8             ; guild: Referral Fee (was B4h)
    mov     r2, #0xA8
.org 0x020734F0             ; guild: Hiring Fee (was B4h)
    mov     r2, #0xAE

; --- name entry ---------------------------------------------------------------------------------------------------------
.org 0x02091160            ; draw the typed name
    bl      kb_draw_name
.org 0x02091724             ; touch: ten 10-pixel letters instead of six 16-pixel ones
    mov     r7, #0x51
    mov     r5, #0x9
.org 0x02091758
    bl      kb_touch_letter
    nop
.org 0x02091778
    cmp     r6, #NAME_MAX
    add     r7, r7, #0xA
.org 0x02091A0C             ; the Space key
    mov     r0, r9
    mov     r1, #0x20
    mov     r2, r7
    bl      kb_insert
    b       0x02091B9C
.org 0x02091B20             ; a letter key
    mov     r0, r9
    mov     r1, r4
    mov     r2, r7
    bl      kb_key
    b       0x02091B9C
.org 0x02091D88             ; right
    mov     r0, r9
    bl      kb_right
    mov     r1, r0
    nop
.org 0x02091E88             ; built the name from key numbers: the name is typed directly now
    bx      lr
.org 0x02091F98             ; voiced / small kana: capital <-> small letter
    b       kb_case
.org 0x02092138
    b       kb_delete
.org 0x02092280             ; cursor under the name: 10 pixels a letter
    b       kb_cursor_x
    nop
kb_cursor_back:
.org 0x02092338
    b       kb_no_cell

.close

; ------------------------------------------------------------------------------------------------------------------------
.create "block.bin", BLOCK

    .ascii  "TGEN"          ; the tools find the pool through these two words
    .word   pool

; NNS character reader for Shift-JIS: r0 = address of the string pointer -> r0 = character, pointer moved on.
; A token continues in the pool; the end of a pool string goes back to what follows the token.
read_char:
    ldr     r1, [r0]
@@again:
    ldrb    r3, [r1]
    cmp     r3, #RESUME
    bhi     @@char
    beq     @@resume
    cmp     r3, #TOKEN
    bne     @@char          ; 0
    ldrb    r2, [r1, #1]
    ldrb    r3, [r1, #2]
    add     r1, r1, #3
    ldr     r12, =resume_at
    str     r1, [r12]
    sub     r2, r2, #0x26
    sub     r3, r3, #0x26
    mov     r12, #89
    mla     r3, r2, r12, r3
    ldr     r1, =pool
    ldr     r3, [r1, r3, lsl #2]
    add     r1, r1, r3
    b       @@again
@@resume:
    ldr     r12, =resume_at
    ldr     r1, [r12]
    b       @@again
@@char:
    cmp     r3, #0x81
    blo     @@one
    cmp     r3, #0xA0
    blo     @@two
    cmp     r3, #0xE0
    blo     @@one
@@two:
    ldrb    r2, [r1, #1]
    add     r1, r1, #2
    str     r1, [r0]
    orr     r0, r2, r3, lsl #8
    bx      lr
@@one:
    add     r1, r1, #1
    str     r1, [r0]
    mov     r0, r3
    bx      lr

; r4 = file, r8 = three lines of 40h bytes -> r4 = behind the lines
read_message:
    mov     r2, #3
@@line:
    mov     r1, r8
@@byte:
    ldrb    r0, [r4], #1
    strb    r0, [r1], #1
    cmp     r0, #0
    bne     @@byte
    add     r8, r8, #0x40
    subs    r2, r2, #1
    bne     @@line
    bx      lr

; r9 = file, r6 = buffer -> r9 = behind the label
read_label:
    mov     r1, r6
@@byte:
    ldrb    r0, [r9], #1
    strb    r0, [r1], #1
    cmp     r0, #0
    bne     @@byte
    bx      lr

; r5 = message box, r3 = bytes already typed in this line -> r2 = their width. Keeps the other registers.
typed_x:
    push    {r0, r1, r3, r4}
    ldr     r0, [r5, #0x3A4]
    add     r0, r5, r0, lsl #6
    add     r0, r0, #0x2DC
    ldr     r1, =advance
    mov     r2, #0
@@next:
    cmp     r3, #0
    ble     @@done
    ldrb    r4, [r0], #1
    sub     r3, r3, #1
    cmp     r4, #0x81
    blo     @@single
    cmp     r4, #0xA0
    blo     @@pair
    cmp     r4, #0xE0
    blo     @@single
@@pair:
    add     r0, r0, #1
    sub     r3, r3, #1
@@single:
    ldrb    r4, [r1, r4]
    add     r2, r2, r4
    b       @@next
@@done:
    pop     {r0, r1, r3, r4}
    bx      lr

; after one typed character: r1 = 1, or 0 when the line ended. Every other character goes straight on to the next.
type_more:
    cmp     r1, #0
    beq     0x0207D8B0
    ldr     r0, =odd_letter
    ldr     r1, [r0]
    eors    r1, r1, #1
    str     r1, [r0]
    bne     0x0207D77C
    movs    r1, #1
    b       0x0207D8B0

; --- name entry; every function takes the object in r0 -------------------------------------------------------------------

; -> r0 = length of the typed name (0 while the offered name stands). Keeps the other registers but r12.
kb_length:
    ldr     r12, [r0, #KB_TYPED]
    cmp     r12, #0
    moveq   r0, #0
    bxeq    lr
    push    {r1}
    add     r1, r0, #KB_NAME & 0xF00
    add     r1, r1, #KB_NAME & 0xFF
    mov     r0, #0
@@next:
    ldrb    r12, [r1, r0]
    cmp     r12, #0
    addne   r0, r0, #1
    bne     @@next
    pop     {r1}
    bx      lr

; an offered name is dropped by the first key: r4 = object
kb_start:
    ldr     r12, [r4, #KB_TYPED]
    cmp     r12, #0
    bxne    lr
    mov     r12, #0
    str     r12, [r4, #KB_CURSOR]
    str     r12, [r4, #KB_NAME]
    str     r12, [r4, #KB_NAME + 4]
    str     r12, [r4, #KB_NAME + 8]
    str     r12, [r4, #KB_NAME + 12]
    mov     r12, #1
    str     r12, [r4, #KB_TYPED]
    bx      lr

; r1 = cell of the grid, r2 = 1 when it was touched
kb_key:
    push    {r4, lr}
    mov     r3, #0
    mov     r12, r1
@@row:                      ; every row has one function key at its end
    cmp     r12, #11
    subhs   r12, r12, #11
    addhs   r3, r3, #1
    bhs     @@row
    sub     r1, r1, r3
    ldr     r3, [r0, #KB_UPPER]
    cmp     r3, #0
    ldrne   r3, =keys_upper
    ldreq   r3, =keys_lower
    ldrb    r1, [r3, r1]
    bl      kb_insert
    pop     {r4, pc}

; r1 = character, r2 = 1 when a cell was touched
kb_insert:
    push    {r4, r5, r6, lr}
    mov     r4, r0
    bl      kb_start
    ldr     r3, [r4, #KB_CURSOR]
    add     r5, r4, #KB_NAME & 0xF00
    add     r5, r5, #KB_NAME & 0xFF
    strb    r1, [r5, r3]
    cmp     r3, #0          ; a capital first letter: go on with small ones
    bne     @@move
    cmp     r1, #'A'
    blo     @@move
    cmp     r1, #'Z'
    movls   r6, #0
    strls   r6, [r4, #KB_UPPER]
@@move:
    add     r3, r3, #1
    cmp     r3, #NAME_MAX
    blo     @@store
    mov     r3, #NAME_MAX - 1
    cmp     r2, #0
    moveq   r6, #CELL_OK
    streq   r6, [r4, #KB_CELL]
@@store:
    str     r3, [r4, #KB_CURSOR]
    mov     r0, r4
    bl      KB_MOVE
    pop     {r4, r5, r6, pc}

; -> r0 = cursor one letter to the right, at most behind the last letter
kb_right:
    push    {r4, lr}
    mov     r4, r0
    bl      kb_length
    ldr     r1, [r4, #KB_CURSOR]
    add     r1, r1, #1
    cmp     r1, r0
    movlo   r0, r1
    cmp     r0, #NAME_MAX - 1
    movhi   r0, #NAME_MAX - 1
    pop     {r4, pc}

; r9 = object, r6 = letter touched -> r0 = object
kb_touch_letter:
    push    {r4, lr}
    mov     r0, r9
    bl      kb_length
    cmp     r0, r6
    movhi   r0, r6
    str     r0, [r9, #KB_CURSOR]
    mov     r0, r9
    pop     {r4, pc}

; -> r0 = 1 when there was nothing to delete
kb_delete:
    push    {r4, lr}
    mov     r4, r0
    ldrb    r1, [r4, #KB_NAME]
    cmp     r1, #0
    moveq   r0, #1
    popeq   {r4, pc}
    ldr     r1, [r4, #KB_TYPED]
    cmp     r1, #0
    bne     @@letter
    bl      kb_start
    mov     r0, #0
    pop     {r4, pc}
@@letter:
    bl      kb_length
    ldr     r1, [r4, #KB_CURSOR]
    cmp     r1, r0
    subhs   r1, r0, #1
    str     r1, [r4, #KB_CURSOR]
    add     r2, r4, #KB_NAME & 0xF00
    add     r2, r2, #KB_NAME & 0xFF
    add     r2, r2, r1
@@shift:
    ldrb    r3, [r2, #1]
    strb    r3, [r2], #1
    cmp     r3, #0
    bne     @@shift
    mov     r0, #0
    pop     {r4, pc}

; the letter under the cursor, or else the one before it
kb_case:
    ldr     r1, [r0, #KB_CURSOR]
    add     r2, r0, #KB_NAME & 0xF00
    add     r2, r2, #KB_NAME & 0xFF
    ldrb    r3, [r2, r1]
    cmp     r3, #0
    bne     @@have
    subs    r1, r1, #1
    bxmi    lr
    ldrb    r3, [r2, r1]
@@have:
    orr     r12, r3, #0x20
    cmp     r12, #'a'
    bxlo    lr
    cmp     r12, #'z'
    bxhi    lr
    eor     r3, r3, #0x20
    strb    r3, [r2, r1]
    bx      lr

; in place of "x = 50h + cursor * 16": r1 = cursor
kb_cursor_x:
    add     r1, r1, r1, lsl #2
    add     r0, r4, #0x160
    mov     r1, r1, lsl #1
    b       kb_cursor_back

; r1 = cell -> r0 = 1 when the cursor can't stand on it: rows 4 and 5 but Default, and the end of the last row
kb_no_cell:
    mov     r0, #0
    cmp     r1, #44
    bxlo    lr
    cmp     r1, #54
    bxeq    lr
    cmp     r1, #66
    movlo   r0, #1
    cmp     r1, #76
    moveq   r0, #1
    bx      lr

; r0 = canvas, r1 = name, r2 = x, r3 = y: a letter every 10 pixels
kb_draw_name:
    ldrb    r12, [r1]
    cmp     r12, #0x80      ; a kana name: as the game did
    bhs     0x02022814
    push    {r4, r5, r6, r7, lr}
    sub     sp, sp, #0xC
    mov     r4, r0
    mov     r5, r1
    mov     r6, r2
    mov     r7, r3
@@next:
    ldrb    r12, [r5], #1
    cmp     r12, #0
    beq     @@done
    str     r12, [sp, #8]
    ldr     r2, =advance    ; in the middle of its cell of 10 px, over the middle of the cursor bar
    ldrb    r2, [r2, r12]
    rsb     r2, r2, #11
    add     r2, r6, r2, lsr #1
    mov     r0, r4
    add     r1, sp, #8
    mov     r3, r7
    bl      0x02022814
    add     r6, r6, #10
    b       @@next
@@done:
    add     sp, sp, #0xC
    pop     {r4, r5, r6, r7, pc}

    .pool

resume_at:  .word 0
odd_letter: .word 0

advance:    .incbin "adv.bin"
keys_upper: .ascii "ABCDEFGHIJKLMNOPQRSTUVWXYZ.-'&0123456789"
keys_lower: .ascii "abcdefghijklmnopqrstuvwxyz.-'&0123456789"
    .align  4
pool:       .incbin "pool.bin"
    .align  32
block_end:
.close
