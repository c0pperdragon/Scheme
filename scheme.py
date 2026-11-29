import sys
import types
from collections import deque 
import traceback

def main():
    if len(sys.argv)>1:
        with open(sys.argv[1]) as fp:
            for line in fp:
                add_to_buffer(line)
    while True:
        v = readvalue()
        if v==None:
            break;
        try:
            r = evaluate_toplevel(v)
            if not (r is None):
                writevalue(r)
                print()
        except Exception as e:
            print(e)    
            traceback.print_tb(e.__traceback__)
            return
            
# convenience 
def PAIR(v):          # is something a scheme pair?
    return isinstance(v,list)
def SYMBOL(v):        # is something a scheme symbol? 
    return isinstance(v,int)
def ONLYSYMBOLS(v):    # does a list (or empty list) only contain symbols?
    while PAIR(v):
        if not SYMBOL(v[0]):
            return False;
        v = v[1]
    return True;
    
# dictionary to keep symbols
symbols = dict()       # identifier -> int
identifiers = []       # int -> identifier

# look up the symbol, or create it if not existing yet
def getsymbol(identifier):
    if identifier in symbols:
        return symbols[identifier]
    s = len(identifiers)
    symbols[identifier] = s
    identifiers.append(identifier)
    return s

# global data storage for symbol values
globalcontext = []  # int -> value 

def defineglobalvalue(symbol, v):
    while len(globalcontext)<=symbol:
        globalcontext.append(globalcontext)
    globalcontext[symbol] = v

# accessing variables from the current/parent environment or global storage
def getvalue(symbol, environment):
    while not (environment is None):
        if symbol is environment[1][0]:
            return environment[1][1]
        else:
            environment = environment[0]
    if symbol>=len(globalcontext) or (globalcontext[symbol] is globalcontext):
        raise Exception("Undefined symbol: "+identifiers[symbol])
    return globalcontext[symbol]
    
def setvalue(symbol,v,environment):
    while not (environment is None):
        if symbol is environment[1][0]:
            environment[1][1] = v
            return
        else:
            environment = environment[0]
    if symbol>=len(globalcontext) or (globalcontext[symbol] is globalcontext):
        raise Exception("Undefined symbol: "+identifiers[symbol])
    globalcontext[symbol] = v

# facility to read scheme data from the input
readbuffer = deque()     # buffers the input broken into strings

def add_to_buffer(line):
    if ";" in line:
        line = line[:line.index(";")]
    tokens = line.replace("("," ( ").replace(")"," ) ").replace("'"," ' ").split()
    readbuffer.extend(tokens)
        
def readvalue():
    if len(readbuffer)<1:
        return None        
    t = readbuffer.popleft()
    
    if t==")": 
        raise Exception("Unexpected ')'")
    if t==".": 
        raise Exception("Unexpected '.'")
    
    if t=="(":
        first = None
        last = None
        dotfound = False
        while True:
            if len(readbuffer)<=0:
                raise Exception("Unexpected EOF inside list")
            t = readbuffer[0]           
            if t==")":
                readbuffer.popleft()
                return first
            elif t==".":
                readbuffer.popleft()
                dotfound = True
            else:
                v = readvalue()
                if dotfound:
                    if last!=None:
                        last[1]=v
                else:
                    if last==None:
                        first = [v, None]
                        last = first
                    else:
                        c = [v, None]
                        last[1] = c
                        last = c
                        
    elif t=="'":
        return [getsymbol("quote"), [readvalue(), None]]
    elif t=="#f":
        return False;
    elif t=="#t":
        return True;
    else:
        try:
            return float(t)
        except ValueError:
            return getsymbol(t)    

# write objects in scheme style
def writevalue(v):
    if v is None:  # empty list
        print("()", end="")
    elif v is True:
        print("#t", end="")
    elif v is False:
        print("#f", end="")
    elif PAIR(v):      # list or dotted pair
        print("(", end="")
        writevalue(v[0])
        v=v[1]
        while PAIR(v):
            print(" ", end="")
            writevalue(v[0])
            v = v[1]
        if v!=None:
            print(" . ", end="")
            writevalue(v)
        print(")", end="")
    elif SYMBOL(v):    # symbol
        print(identifiers[v], end="")
    elif isinstance(v,float):   # numeric
        if v.is_integer():
            print(int(v), end="")
        else:
            print(v, end="")        
    elif isinstance(v,types.FunctionType):  # built-in function
        print("#B", end="")
        print(hash(v), end="")
    else:                      # unknown
        print("?",v, end="")
                    

# built-in functions
def builtin_null(a):
    if not PAIR(a):
        raise Exception("Need argument for 'null")
    if a[0] is None:
        return True
    else:
        return False
def builtin_car(a):
    if not PAIR(a):
        raise Exception("Need argument for 'car")
    p0 = a[0]
    if not PAIR(p0):
        raise Exception("Pair expected as argument for 'car'")
    return p0[0]
def builtin_cdr(a):
    if not PAIR(a):
        raise Exception("Need argument for 'cdr")
    p0 = a[0]
    if not PAIR(p0):
        raise Exception("Pair expected as argument for 'cdr'")
    return p0[1]
def builtin_cons(a):
    if not (PAIR(a) and PAIR(a[1])):
        raise Exception("Need 2 arguments for 'cons'")
    return [ a[0], a[1][0] ]
def builtin_list(a):
    return a
def builtin_append(a):
    if not PAIR(a):
        raise Exception("Wrong number of arguments for 'append'")        
    totallist = None
    last = None
    while PAIR(a[1]):
        l = a[0]
        a = a[1]
        while PAIR(l):
            e = [l[0], None]
            l = l[1]                
            if totallist is None:
                totallist = e
            else:
                last[1] = e
            last = e
    if totallist is None:
        return a[0]
    else:
        last[1] = a[0]
        return totallist
def builtin_plus(a):
    sum = 0
    while PAIR(a):
        x = a[0]
        a = a[1]
        if not isinstance(x,float):
            raise Exception("Number expected for '+'")
        sum = sum+x
    return sum    
def builtin_minus(a):
    if not PAIR(a):
        raise Exception("At least one argument expected for '-'")        
    sum = None
    while PAIR(a):
        x = a[0]
        a = a[1]
        if not isinstance(x,float):
            raise Exception("Number expected for '-'")
        if sum is None:
            sum = x
        else:
            sum = sum-x
    return sum
def builtin_less(a):
    if not (PAIR(a) and PAIR(a[1])):
        raise Exception("Need 2 arguments for '<'")
    if not (isinstance(a[0],float) and isinstance(a[1][0],float)):
        raise Exception("Need numbers for '<'")
    return a[0] < a[1][0]
def builtin_lessequal(a):
    if not (PAIR(a) and PAIR(a[1])):
        raise Exception("Need 2 arguments for '<='")
    if not (isinstance(a[0],float) and isinstance(a[1][0],float)):
        raise Exception("Need numbers for '<='")
    return a[0] <= a[1][0]
def builtin_greater(a):
    if not (PAIR(a) and PAIR(a[1])):
        raise Exception("Need 2 arguments for '>'")
    if not (isinstance(a[0],float) and isinstance(a[1][0],float)):
        raise Exception("Need numbers for '>'")
    return a[0] > a[1][0]
def builtin_greaterequal(a):
    if not (PAIR(a) and PAIR(a[1])):
        raise Exception("Need 2 arguments for '>='")
    if not (isinstance(a[0],float) and isinstance(a[1][0],float)):
        raise Exception("Need numbers for '>='")
    return a[0] >= a[1][0]
def builtin_not(a):
    if not PAIR(a):
        raise Exception("Need argument for 'not")
    if a[0] is False:
        return True
    else:
        return False
def builtin_display(a):
    if not PAIR(a):
        raise Exception("Need argument for 'display")
    writevalue(a[0])
def builtin_newline(a):
    print()
def builtin_eval(a): 
    raiseException("'eval' needs to be implemented in evaluation engine")
def builtin_callcc(a):
    raiseException("'call/cc' needs to be implemented in evaluation engine")

# predefined symbols used for syntax
symbol_λ = getsymbol("λ")
symbol_Ω = getsymbol("Ω")
symbol_quote = getsymbol("quote")
symbol_define = getsymbol("define")
symbol_lambda = getsymbol("lambda")
symbol_if = getsymbol("if")
symbol_begin = getsymbol("begin")
symbol_let = getsymbol("let")
symbol_set = getsymbol("set!")

defineglobalvalue(getsymbol("null?"), builtin_null)
defineglobalvalue(getsymbol("car"), builtin_car)
defineglobalvalue(getsymbol("cdr"), builtin_cdr)
defineglobalvalue(getsymbol("cons"), builtin_cons)
defineglobalvalue(getsymbol("list"), builtin_list)
defineglobalvalue(getsymbol("append"), builtin_append)
defineglobalvalue(getsymbol("+"), builtin_plus)
defineglobalvalue(getsymbol("-"), builtin_minus)
defineglobalvalue(getsymbol("<"), builtin_less)
defineglobalvalue(getsymbol("<="), builtin_lessequal)
defineglobalvalue(getsymbol(">"), builtin_greater)
defineglobalvalue(getsymbol(">="), builtin_greaterequal)
defineglobalvalue(getsymbol("not"), builtin_not)
defineglobalvalue(getsymbol("display"), builtin_display)
defineglobalvalue(getsymbol("newline"), builtin_newline)
defineglobalvalue(getsymbol("eval"), builtin_eval)
defineglobalvalue(getsymbol("call/cc"), builtin_callcc)
defineglobalvalue(getsymbol("call-with-current-continuation"), builtin_callcc)

    
# evaluation of a top-level element
# it is only here, that define is allowed
def evaluate_toplevel(v):
    if PAIR(v) and v[0] is symbol_define:
        tail = v[1]
        if PAIR(tail) and PAIR(tail[1]):
            p0 = tail[0]
            if SYMBOL(p0):     # define a global symbol
                defineglobalvalue(p0, evaluate(tail[1][0]))
                return None
            elif PAIR(p0) and ONLYSYMBOLS(p0):  # define a symbol as a function
                defineglobalvalue(p0[0], [symbol_λ, [None, [p0[1], tail[1]]]])
                return None
            else:
                raise Exception("Wrong syntax for 'define'")
    else:
        return evaluate(v)

        
# evaluation implementation that uses generator functions  
def evaluate_with_generators(v):
    global current_generator
    current_generator = ev_g(v,None)
    try:
        # work through generators as requested by the computation run
        while True:
            current_generator = current_generator.__next__()
    except StopIteration as e:
        return e.value
    
# evaluation using generators to implement the state machine
# the environment is either None, or a scheme-list of this form:
#   (parent-environment, (symbol . value))
def ev_g(v, environment):
    # to avoid many recursions, some goto's would be very convenient
    # in lack of goto, use a loop and many continues 
    while True:
        # symbol look-up, either local or global environments
        if SYMBOL(v):
            return getvalue(v,environment)
        # list evaluation
        elif PAIR(v):  
            head = v[0]
            tail = v[1]
            # some syntax contructs start with a hardcoded symbol
            if head is symbol_quote:
                if not PAIR(tail):
                    raise Exception("Wrong syntax for 'quote'")
                return tail[0]
            elif head is symbol_lambda:   # define a lambda function
                if not( PAIR(tail) and PAIR(tail[1]) and ONLYSYMBOLS(tail[0]) ):
                    raise Exception("Wrong syntax for 'lambda'")
                return [symbol_λ, [environment, [tail[0], tail[1] ]]]   
            elif head is symbol_begin:
                if not PAIR(tail):
                    raise Exception("Wrong syntax for 'begin'")
                v = tail
                pass     # no return/continue: evaluate the whole list
            elif head is symbol_if:
                if not (PAIR(tail) and PAIR(tail[1])):
                    raise Exception("Wrong syntax for 'if'")
                v = yield from ev_g(tail[0],environment)
                if not (v is False):
                    v = tail[1][0]     
                    continue    # proper tail-end recursion
                elif PAIR(tail[1][1]):
                    v = tail[1][1]  
                    pass     # evalute the whole trailing list 
                else:
                    return None
            elif head is symbol_set:
                if not (PAIR(tail) and SYMBOL(tail[0]) and PAIR(tail[1])):
                    raise Exception("Wrong syntax for 'set!'")
                v = yield from ev_g(tail[1][0], environment)   
                setvalue(tail[0], v, environment)
                return None
            elif head is symbol_let:
                if not ( PAIR(tail) and PAIR(tail[1]) and PAIR(tail[0]) ):
                    raise Exception("Wrong syntax for 'let'")
                newenvironment = environment
                varlist = tail[0]
                while PAIR(varlist):
                    vardef = varlist[0]
                    varlist = varlist[1]
                    if not ( PAIR(vardef) and PAIR(vardef[1]) and SYMBOL(vardef[0]) ):
                        raise Exception("Wrong syntax for variable declarator in 'let'")
                    v = yield from ev_g(vardef[1][0], environment)
                    newenvironment = [newenvironment, [vardef[0], v]]
                environment = newenvironment  # extend environment by new variables
                v = tail[1]
                pass     # no return/continue: evaluate the whole list
            # other functions evaluate all parameters before the call                
            else:
                func = yield from ev_g(head, environment)
                arguments = None
                lastarg = None
                while PAIR(tail):
                    v = yield from ev_g(tail[0],environment)
                    tail = tail[1]
                    if arguments is None:
                        arguments = [v, None]
                        lastarg = arguments
                    else:
                        lastarg[1] = [v, None]
                        lastarg = lastarg[1]
                if func is builtin_eval:    # built-in functions with special handling
                    if not PAIR(arguments):
                        raise Exeption("'eval' expects 1 argument")
                    v = arguments[0]
                    continue
                elif func is builtin_callcc:
                    if not PAIR(arguments):
                        raise Exception("'call/cc' expects 1 argument")
                    # continuation descriptor
                    cc = [symbol_Ω, [current_generator, None]]
                    # construct a code sequence to call everything in correct sequence
                    qcc = [symbol_quote, [cc, None]]
                    qarg = [symbol_quote, [arguments[0], None]]
                    call = [qcc, [ [qarg,[qcc,None]], None ] ]  # (<cc> (<arg> <cc>))
                    yield ev_g(call, None)  # let dispatcher switch generators to evaluate this
                    return cc[1][1]  # when resuming here, the return value is already present
                elif isinstance(func,types.FunctionType): # built-in function
                    return func(arguments)
                elif PAIR(func) and (func[0] is symbol_λ): # lambda function
                    environment = func[1][0]    # use environment of the function definition
                    parameters = func[1][1][0]  
                    while PAIR(parameters):     # extend environment by parameters
                        if not PAIR(arguments):
                            raise Exception("Too few arguments for function call")
                        environment = [environment, [ parameters[0], arguments[0] ] ]
                        parameters = parameters[1]
                        arguments = arguments[1]
                    v = func[1][1][1]
                    pass    # no return/continue: evaluate the whole list
                elif PAIR(func) and (func[0] is symbol_Ω) and PAIR(func[1]):  # continuation descriptor                    
                    gen = func[1][0]
                    if gen is None: # continuation was already used
                        return func[1][1]
                    else: # memorize the return value and continue at continuation
                        func[1][0] = None   # only use once
                        func[1][1] = arguments[0] if PAIR(arguments) else None
                        yield gen
                        return None
                else:
                    raise Exception("Calling non-procedure")
            # this position can be reached from the big list evaluation if-clause
            # by just falling out at the end without continue or return.
            # here, v must be a list, all elements are evaluated and the last result is the overall result
            while PAIR(v[1]): # not yet reached the last expression
                yield from ev_g(v[0],environment)
                v = v[1]
            v = v[0]
            l = 1
            continue     # proper tail-end recursion
        # everything else just evaluates to itself
        else:
            return v

# implementation as state machine with an explicit stack, completely contained in a single function
def evaluate_without_recursion(v):
    environment = None 
    s = [0, None]  # stack structure used by operations to know where to continue  
    l = 1  # initial state of the state machine
    while l>0:  # run until hitting the prepared '0' on the stack        
        
        if l==1:     # evaluate v and continue according to stack after that
            # symbol look-up, either local or global environments
            if SYMBOL(v):
                v = getvalue(v,environment)
                l,s = s[0],s[1]  # l = s.pop()
                continue                
            # list evaluation
            elif PAIR(v):  
                head = v[0]
                tail = v[1]
                # some syntax contructs start with a hardcoded symbol
                if head is symbol_quote:
                    if not PAIR(tail):
                        raise Exception("Wrong syntax for 'quote'")
                    v = tail[0]
                    l,s = s[0],s[1]  # l = s.pop() 
                    continue
                elif head is symbol_lambda:   # define a lambda function
                    if not( PAIR(tail) and PAIR(tail[1]) and ONLYSYMBOLS(tail[0]) ):
                        raise Exception("Wrong syntax for 'lambda'")
                    v = [symbol_λ, [environment, [tail[0], tail[1] ]]]   
                    l,s = s[0],s[1]  # l = s.pop()
                    continue
                elif head is symbol_begin:
                    if not PAIR(tail):
                        raise Exception("Wrong syntax for 'begin'")
                    v = tail
                    l = 2
                    continue
                elif head is symbol_if:   # if-clause 
                    if not (PAIR(tail) and PAIR(tail[1])):
                        raise Exception("Wrong syntax for 'if'")
                    s=[tail[1],s] # list containing the true and false branches
                    s=[4,s]       # where to continue after evaluating condition
                    v = tail[0]       # the condition needs to be evaluated first
                    l = 1
                    continue                    
                elif head is symbol_set:
                    if not (PAIR(tail) and SYMBOL(tail[0]) and PAIR(tail[1])):
                        raise Exception("Wrong syntax for 'set!'")
                    s=[tail[0],s]    # the symbol that needs to be set
                    s=[5,s]          # where to continue after evaluation
                    v = tail[1][0]
                    l = 1
                    continue
                elif head is symbol_let:
                    if not ( PAIR(tail) and PAIR(tail[1]) and PAIR(tail[0]) ):
                        raise Exception("Wrong syntax for 'let'")
                    vardef = tail[0][0]
                    if not ( PAIR(vardef) and PAIR(vardef[1]) and SYMBOL(vardef[0]) ):
                        raise Exception("Wrong syntax for variable declarator in 'let'")                    
                    s=[tail[1],s]       # expressions to be evaluated later with the new bindings
                    s=[tail[0][1],s]    # list of remaining variable definition blocks, if any
                    s=[vardef[0],s]     # symbol that will be added to environment
                    s=[environment,s]   # the environment (state 6 will not know if it was already extended)
                    s=[6,s]             # second half of 'let'                      
                    v = vardef[1][0]    # expression, whose value will be used for the symbol
                    l = 1
                    continue
                # other functions evaluate all parameters before the call                
                else:  
                    s=[tail,s]      # tail
                    s=[None,s]      # arguments
                    s=[None,s]      # lastarg
                    s=[8,s]         # second state of general function argument evaluation
                    v = head
                    l = 1
                    continue
            # everything else just evaluates to itself
            else:
                l,s = s[0],s[1]
                continue 
        elif l==2:     # evaluate all elements of a list in sequence, the last returns its value
            if PAIR(v[1]):     # not yet reached the last expression                    
                s=[v[1],s]     # memorize remainder of the list to evaluate
                s=[3,s]      # where to continue after evaluation
                v = v[0]        # what to evaluate
                l = 1
                continue
            else:   # last expression
                v = v[0]
                l = 1
                continue     # proper tail-end recursion   
        elif l==3:   # after evaluation of a list item
            v,s = s[0],s[1]
            l = 2
            continue                
        elif l==4:   # second part of if
            tail,s = s[0],s[1]
            if not (v is False):
                v = tail[0]     
                l = 1
                continue    # proper tail-end recursion
            elif PAIR(tail[1]):
                v = tail[1]  
                l = 2
                continue    # proper tail-end recursion
            else:
                v = None    # evaluates to None if condition is false and no else branch
                l,s = s[0],s[1]
                continue
        elif l==5:   # second part of set!
            sym,s = s[0],s[1]
            setvalue(sym,v,environment)
            v = None
            l,s = s[0],s[1]
            continue
        elif l==6:   # second part of let
            newenvironment,s = s[0],s[1]  # possibly already extended environment
            sym,s = s[0],s[1]       # the symbol that is set
            varlist,s = s[0],s[1]   # list of the remaining variable definition blocks 
                                    # list of expressions to be evaluated remains on the stack            
            newenvironment = [newenvironment, [sym, v]] # extend the new environment
            if PAIR(varlist):  # have more variables to initialize
                vardef = varlist[0]
                varlist = varlist[1]
                if not ( PAIR(vardef) and PAIR(vardef[1]) and SYMBOL(vardef[0]) ):
                    raise Exception("Wrong syntax for variable declarator in 'let'")
                s=[varlist,s]        # remaining variable definition blocks    
                s=[vardef[0],s]      # symbol that will be added to environment
                s=[newenvironment,s] # the extended environment
                s=[6,s]              # second half of 'let'                      
                v=vardef[1][0]
                l = 1
                continue
            else:
                v,s = s[0],s[1] # list of expressions to be evaluated is finally taken from stack
                s=[environment,s] # insert intermediate state to restore environment later
                s=[9,s]
                environment = newenvironment
                l = 2
                continue
        elif l==8:    # second part of general function evaluation
            lastarg,s = s[0],s[1]
            arguments,s = s[0],s[1]
            tail,s = s[0],s[1]
            # collect function and arguments
            if arguments is None:
                arguments = [v, None]
                lastarg = arguments
            else:
                lastarg[1] = [v, None]
                lastarg = lastarg[1]
            # if need to evaluate more arguments (pass variables through stack)
            if PAIR(tail):
                s = [tail[1],s]
                s = [arguments,s]
                s = [lastarg,s]
                v = tail[0]
                s = [8,s]  # continue with this state
                l = 1
                continue
            func = arguments[0]
            arguments = arguments[1]            
            # do the evaluation of the function itself
            if func is builtin_eval:    # built-in functions with special handling
                if not PAIR(arguments):
                    raise Exeption("'eval' expects 1 argument")
                v = arguments[0]
                l = 1   # evaluate again
                continue
            elif func is builtin_callcc:
                if not PAIR(arguments):
                    raise Exception("'call/cc' expects 1 argument")
                # make continuation descriptor
                cc = [symbol_Ω, [s, None]]
                # construct a code sequence to call the function
                qcc = [symbol_quote, [cc, None]]
                qarg = [symbol_quote, [arguments[0], None]]
                v = [qarg,[qcc,None]]  # (<arg> <cc>)
                l = 1     # evaluate this sequence and continue with our continuation
                continue
            elif isinstance(func,types.FunctionType): # built-in function
                v = func(arguments)
                l,s = s[0],s[1]
                continue
            elif PAIR(func) and (func[0] is symbol_λ): # lambda function
                s = [environment,s]        # later, need to switch back to original environment
                s = [9,s]
                environment = func[1][0]    # use environment of the function definition
                parameters = func[1][1][0]  
                while PAIR(parameters):     # extend environment by parameters
                    if not PAIR(arguments):
                        raise Exception("Too few arguments for function call")
                    environment = [environment, [ parameters[0], arguments[0] ] ]
                    parameters = parameters[1]
                    arguments = arguments[1]
                v = func[1][1][1]
                l = 2              # evaluate the whole list
                continue  
            elif PAIR(func) and (func[0] is symbol_Ω) and PAIR(func[1]):  # continuation descriptor                    
                cont = func[1][0]
                if not (cont is None): # continuation still available 
                    func[1][0] = None   # only use once
                    func[1][1] = arguments[0] if PAIR(arguments) else None
                    v = None
                    s = cont
                v = func[1][1]
                l,s = s[0],s[1]
                continue
            else:
                raise Exception("Calling non-procedure")           
        elif l==9:      # intermediate state to switch back to a previous environment
             environment,s = s[0],s[1]
             l,s = s[0],s[1]
             continue
     # after encountering '0' on the continuation stack       
    return v
    
# decide on an evaluation engine
#evaluate = evaluate_with_generators  
evaluate = evaluate_without_recursion
main()