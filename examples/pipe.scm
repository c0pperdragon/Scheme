; pipe facility
( define (makepipe receiver)
  ( let ((pipe (cons 'the-pipe '()) ))
    ( call/cc 
      ( lambda (cc1)
        ( call/cc
          ( lambda (cc2)
            (set-cdr! pipe cc2) ; continuation for the first receiver action
            (cc1)               ; finish the inner block
          ) )
          (receiver pipe) ) ) 
    (sendto pipe '())           ; preliminary data to get the pipe going 
    pipe ) ) 
 
( define (receivefrom pipe)
  ( let ((s (cdr pipe)))    ; continuation of sender
    ( call/cc               ; what is passed from the sender is returned here
      ( lambda (cc) 
        (set-cdr! pipe cc)  ; store receiver continuation         
        (s) ) ) 
        ) )         ; let sender send something
    
( define (sendto pipe data)
  ( let ((r (cdr pipe)))    ; continuation of receiver
    ( call/cc 
      ( lambda (cc) 
        (set-cdr! pipe cc)  ; store sender continuation 
        (r data) ) )        ; let receiver continue with data
    '() ) )                 ; nothing to return

; user code with 2 pipes to pump data from 'produce' via 'process' to 'consume'
( define (produce pipe n)
  ( if (<= n 10)
    ( begin
      (sendto pipe (* n n))
      (produce pipe (+ n 1)) ) ) )
      
( define (process inpipe outpipe sum)
  ( let ((data (receivefrom inpipe)))
      (set! sum (+ sum data))
      (sendto outpipe (list data sum))
      (process inpipe outpipe sum) ) )
      
( define (consume pipe linenumber)
  ( let ((data (receivefrom pipe)))
    (display (list linenumber data))
    (newline) )
  (consume pipe (+ linenumber 1)) )

(define p2 (makepipe (lambda (pipe) (consume pipe 1) )))
(define p1 (makepipe (lambda (pipe) (process pipe p2 0) )))
(produce p1 -3)   ; run producer 
