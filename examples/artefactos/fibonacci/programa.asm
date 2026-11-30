; MiniLang -> MLVM (máquina de pila). Generado automáticamente.
.globals k

.func main 0 0
    ; k = 0
    PUSH 0
    STOREG k
L4:
    ; t1 = k <= 10
    LOADG k
    PUSH 10
    LE
    STORE t1
    ; ifFalse t1 goto L5
    LOAD t1
    JZ L5
    ; param k
    LOADG k
    ; t2 = call fib, 1
    CALL fib 1
    STORE t2
    ; print t2
    LOAD t2
    PRINT
    ; t3 = k + 1
    LOADG k
    PUSH 1
    ADD
    STORE t3
    ; k = t3
    LOAD t3
    STOREG k
    ; goto L4
    JMP L4
L5:
    ; param 30
    PUSH 30
    ; t4 = call fib_iter, 1
    CALL fib_iter 1
    STORE t4
    ; print t4
    LOAD t4
    PRINT
    ; param 15
    PUSH 15
    ; t5 = call fib, 1
    CALL fib 1
    STORE t5
    ; param 15
    PUSH 15
    ; t6 = call fib_iter, 1
    CALL fib_iter 1
    STORE t6
    ; t7 = t5 == t6
    LOAD t5
    LOAD t6
    EQ
    STORE t7
    ; print t7
    LOAD t7
    PRINT
    HALT
.end

.func fib 1 1
.params n
    ; t1 = n < 2
    LOAD n
    PUSH 2
    LT
    STORE t1
    ; ifFalse t1 goto L1
    LOAD t1
    JZ L1
    ; return n
    LOAD n
    RETV
L1:
    ; t2 = n - 1
    LOAD n
    PUSH 1
    SUB
    STORE t2
    ; param t2
    LOAD t2
    ; t3 = call fib, 1
    CALL fib 1
    STORE t3
    ; t4 = n - 2
    LOAD n
    PUSH 2
    SUB
    STORE t4
    ; param t4
    LOAD t4
    ; t5 = call fib, 1
    CALL fib 1
    STORE t5
    ; t6 = t3 + t5
    LOAD t3
    LOAD t5
    ADD
    STORE t6
    ; return t6
    LOAD t6
    RETV
.end

.func fib_iter 1 1
.params n
    ; a = 0
    PUSH 0
    STORE a
    ; b = 1
    PUSH 1
    STORE b
    ; i = 0
    PUSH 0
    STORE i
L2:
    ; t1 = i < n
    LOAD i
    LOAD n
    LT
    STORE t1
    ; ifFalse t1 goto L3
    LOAD t1
    JZ L3
    ; t2 = a + b
    LOAD a
    LOAD b
    ADD
    STORE t2
    ; sig = t2
    LOAD t2
    STORE sig
    ; a = b
    LOAD b
    STORE a
    ; b = t2
    LOAD t2
    STORE b
    ; t3 = i + 1
    LOAD i
    PUSH 1
    ADD
    STORE t3
    ; i = t3
    LOAD t3
    STORE i
    ; goto L2
    JMP L2
L3:
    ; return a
    LOAD a
    RETV
.end
