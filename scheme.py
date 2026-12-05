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
            if not isinstance(r,dict):
                writevalue(r)
                print()
        except Exception as e:
            print(e)    
#            traceback.print_tb(e.__traceback__)
            
# convenience 
def PAIR(v):          # is something a scheme pair?
    return isinstance(v,list)
def SYMBOL(v):        # is something a scheme symbol? 
    return isinstance(v,tuple)
def ONLYSYMBOLS(v):    # does a list (or empty list) only contain symbols?
    while PAIR(v):
        if not SYMBOL(v[0]):
            return False;
        v = v[1]
    return True;
def NUMBER(v):         # is some numerical type?
    return isinstance(v,int) or isinstance(v,float)
    
# dictionary to keep symbols in their form as tuple
symbols = dict()       # identifier -> ( identifier )

# look up the symbol, or assign it if not existing yet
def getsymbol(identifier):
    if identifier in symbols:
        return symbols[identifier]
    s = ( identifier , )
    symbols[identifier] = s
    return s

# predefined symbols
symbol_quote = getsymbol("quote")
symbol_λ = getsymbol("λ")
symbol_Ω = getsymbol("Ω")
symbol_define = getsymbol("define")
symbol_lambda = getsymbol("lambda")
symbol_if = getsymbol("if")
symbol_begin = getsymbol("begin")
symbol_let = getsymbol("let")
symbol_set = getsymbol("set!")


# global data storage for symbol values
globalcontext = dict()  # symbol -> value 

def defineglobalvalue(symbol, v):
    globalcontext[symbol] = v

# accessing variables from the current/parent environment or global storage
def getvalue(symbol, environment):
    while PAIR(environment):
        if symbol is environment[0][0]:
            return environment[0][1]
        else:
            environment = environment[1]
    if not (symbol in globalcontext):
        raise Exception("Undefined symbol: "+symbol[0])
    return globalcontext[symbol]
    
def setvalue(symbol,v,environment):
    while PAIR(environment):
        if symbol is environment[0][0]:
            environment[0][1] = v
            return
        else:
            environment = environment[1]
    if not (symbol in globalcontext):
        raise Exception("Undefined symbol: "+symbol[0])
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
        return [symbol_quote, [readvalue(), None]]
    elif t=="#f":
        return False;
    elif t=="#t":
        return True;
    else:
        try:
            return int(t)
        except ValueError:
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
    elif SYMBOL(v): 
        print(v[0], end="")
    elif NUMBER(v):
        print(v, end="")        
    elif isinstance(v,types.FunctionType):  # built-in function
        print("#B", end="")
        print(hash(v), end="")
    elif isinstance(v,dict):  # continuation
        if v[0]==None:
            print("#C:used", end="")
        else:    
            print("#C:waiting", end="")
    else:                      # unknown
        print("?", end="")
        print(v, end="")      

# built-in functions take num arguments in list a, starting at postion start. 
# the first parameter is the function pointer itself, so num is always 1 more as you would expect 
def builtin_null(a,start,num):
    if num<=1:
        raise Exception("Need argument for 'null")
    if a[start+1] is None:
        return True
    else:
        return False
def builtin_pair(a,start,num):
    if num<2:
        raise Exception("Need argument for 'pair?")
    if PAIR(a[start+1]):
        return True
    else:
        return False
def builtin_car(a,start,num):
    if num<2:
        raise Exception("Need argument for 'car")
    p0 = a[start+1]
    if not PAIR(p0):
        raise Exception("Pair expected as argument for 'car'")
    return p0[0]
def builtin_cdr(a,start,num):
    if num<2:
        raise Exception("Need argument for 'cdr")
    p0 = a[start+1]
    if not PAIR(p0):
        raise Exception("Pair expected as argument for 'cdr'")
    return p0[1]
def builtin_cons(a,start,num):
    if num<3:
        raise Exception("Need 2 arguments for 'cons'")
    return [ a[start+1], a[start+2] ]
def builtin_list(a,start,num):
    head = None
    for i in range(num-1):
        head = [ a[start+num-1-i], head ]
    return head
def builtin_append(a,start,num):
    if num<2:
        return None
    if num<3:
        return a[start+1]
    head = None
    last = None
    for i in range(num-2):
        p = a[start+1+i]
        while PAIR(p):
            if head is None:
                head = [p[0], None]
                last = head
            else:
                last[1] = [p[0],None]
                last = last[1]
            p = p[1]
    if head is None:
        return a[start+num-1]
    else:
        last[1] = a[start+num-1]
        return head
def builtin_setcdr(a,start,num):
    if num<3:
        raise Exception("Need 2 arguments for 'set-cdr!'")
    p0 = a[start+1]
    if not PAIR(p0):
        raise Exception("Pair expected as firs argument for 'set-cdr!'")
    p0[1] = a[start+2]
    return None
def builtin_plus(a,start,num):
    sum = 0
    for i in range(num-1):
        x = a[start+1+i]
        if not NUMBER(x):
            raise Exception("Number expected for '+'")
        sum = sum+x
    return sum
def builtin_minus(a,start,num):
    if num<2:
        raise Exception("At least one argument expected for '-'")
    sum = None
    for i in range(num-1):
        x = a[start+1+i]
        if not NUMBER(x):
            raise Exception("Number expected for '-'")
        if sum is None:
            sum = x
        else:
            sum = sum-x
    return sum
def builtin_mul(a,start,num):
    prod = 1
    for i in range(num-1):
        x = a[start+1+i]
        if not NUMBER(x):
            raise Exception("Number expected for '*'")
        prod = prod*x
    return prod    
def builtin_less(a,start,num):
    if num<3:
        raise Exception("Need 2 arguments for '<'")
    if not (NUMBER(a[start+1]) and NUMBER(a[start+2])):
        raise Exception("Need numbers for '<'")
    return a[start+1] < a[start+2]
def builtin_lessequal(a,start,num):
    if num<3:
        raise Exception("Need 2 arguments for '<='")
    if not (NUMBER(a[start+1]) and NUMBER(a[start+2])):
        raise Exception("Need numbers for '<='")
    return a[start+1] <= a[start+2]
def builtin_greater(a,start,num):
    if num<3:
        raise Exception("Need 2 arguments for '>'")
    if not (NUMBER(a[start+1]) and NUMBER(a[start+2])):
        raise Exception("Need numbers for '>'")
    return a[start+1] > a[start+2]
def builtin_greaterequal(a,start,num):
    if num<3:
        raise Exception("Need 2 arguments for '>='")
    if not (NUMBER(a[start+1]) and NUMBER(a[start+2])):
        raise Exception("Need numbers for '>='")
    return a[start+1] >= a[start+2]
def builtin_not(a,start,num):
    if num<2:
        raise Exception("Need argument for 'not")
    if a[start+1] is False:
        return True
    else:
        return False
def builtin_display(a,start,num):
    if num<2:
        raise Exception("Need argument for 'display")
    writevalue(a[start+1])
def builtin_newline(a,start,num):
    print()
def builtin_exit(a,start,num):
    sys.exit()
def builtin_eval(a,start,num): 
    raise Exception("'eval' needs to be implemented in evaluation engine")
def builtin_callcc(a,start,num):
    raise Exception("'call/cc' needs to be implemented in evaluation engine")

defineglobalvalue(getsymbol("null?"), builtin_null)
defineglobalvalue(getsymbol("pair?"), builtin_pair)
defineglobalvalue(getsymbol("car"), builtin_car)
defineglobalvalue(getsymbol("cdr"), builtin_cdr)
defineglobalvalue(getsymbol("cons"), builtin_cons)
defineglobalvalue(getsymbol("list"), builtin_list)
defineglobalvalue(getsymbol("append"), builtin_append)
defineglobalvalue(getsymbol("set-cdr!"), builtin_setcdr)
defineglobalvalue(getsymbol("+"), builtin_plus)
defineglobalvalue(getsymbol("-"), builtin_minus)
defineglobalvalue(getsymbol("*"), builtin_mul)
defineglobalvalue(getsymbol("<"), builtin_less)
defineglobalvalue(getsymbol("<="), builtin_lessequal)
defineglobalvalue(getsymbol(">"), builtin_greater)
defineglobalvalue(getsymbol(">="), builtin_greaterequal)
defineglobalvalue(getsymbol("not"), builtin_not)
defineglobalvalue(getsymbol("display"), builtin_display)
defineglobalvalue(getsymbol("newline"), builtin_newline)
defineglobalvalue(getsymbol("exit"), builtin_exit)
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
                return dict()   # successful, but will not create console output
            elif PAIR(p0) and ONLYSYMBOLS(p0):  # define a symbol as a function
                defineglobalvalue(p0[0], [symbol_λ, [None, [p0[1], tail[1]]]])
                return dict()   # successful, but will not create console output    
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
                    v = tail[1][1][0]  
                    continue 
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
                    newenvironment = [ [vardef[0], v], newenvironment]
                environment = newenvironment  # extend environment by new variables
                v = tail[1]
                pass     # no return/continue: evaluate the whole list
            # other functions evaluate all parameters before the call                
            else:
                func = yield from ev_g(head, environment)
                arguments = []
                while PAIR(tail):
                    v = yield from ev_g(tail[0],environment)
                    arguments.append(v)
                    tail = tail[1]
                if func is builtin_eval:    # built-in functions with special handling
                    if len(arguments)<1:
                        raise Exeption("'eval' expects 1 argument")
                    v = arguments[0]
                    continue
                elif func is builtin_callcc:
                    if len(arguments)<1:
                        raise Exception("'call/cc' expects 1 argument")
                    # continuation descriptor
                    cc = { 0: current_generator, 1:None };
                    # construct a code sequence to call everything in correct sequence
                    qcc = [symbol_quote, [cc, None]]
                    qarg = [symbol_quote, [arguments[0], None]]
                    call = [qcc, [ [qarg,[qcc,None]], None ] ]  # (<cc> (<arg> <cc>))
                    yield ev_g(call, None)  # let dispatcher switch generators to evaluate this
                    return cc[1] # when resuming here, the return value is already present
                elif isinstance(func,types.FunctionType): # built-in function
                    return func(arguments, -1, 1+len(arguments))
                elif PAIR(func) and (func[0] is symbol_λ): # lambda function
                    environment = func[1][0]    # use environment of the function definition
                    parameters = func[1][1][0]  
                    i = 0
                    while PAIR(parameters):     # extend environment by parameters
                        if i>=len(arguments):
                            raise Exception("Too few arguments for function call")
                        environment = [ [ parameters[0], arguments[i] ], environment ]
                        parameters = parameters[1]
                        i = i+1
                    v = func[1][1][1]
                    pass    # no return/continue: evaluate the whole list
                elif isinstance(func, dict):  # continuation descriptor                    
                    g = func[0]
                    if g is None:
                        raise Exception("Continuation can only be restarted once");
                    func[0] = None
                    func[1] = arguments[0] if len(arguments)>0 else None 
                    yield g
                    raise Exception("This code path should never be reached")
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

### implementation as state machine with an explicit stack made from pairs
def evaluate_with_stack_as_pairs(v):
    environment = None 
    s = [0, None]  # stack structure used by operations to know where to continue  
    l = 1  # initial state of the state machine
    while True:  # run until hitting the prepared '0' on the stack        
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
                    s=[[],s]        # arguments as python list
                    s=[7,s]         # second state of general function argument evaluation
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
                v = tail[1][0]  
                l = 1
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
            newenvironment = [ [sym, v], newenvironment] # extend the new environment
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
        elif l==7:    # second part of general function evaluation
            arguments,s = s[0],s[1]
            tail,s = s[0],s[1]
            arguments.append(v)
            # if need to evaluate more arguments (pass variables through stack)
            if PAIR(tail):
                s = [tail[1],s]
                s = [arguments,s]
                v = tail[0]
                s = [7,s]  # continue with this state
                l = 1
                continue
            # seperate out the function object
            func = arguments[0] # arguments[0] still also has the function 
            # call the function
            if func is builtin_eval:    # built-in function with special handling
                if len(arguments)<2:
                    raise Exeption("'eval' expects 1 argument")
                v = arguments[1]
                l = 1   # evaluate again
                continue
            elif func is builtin_callcc:
                if len(arguments)<2:
                    raise Exception("'call/cc' expects 1 argument")
                # make continuation descriptor, which will be last argument for the function call
                v = { 0:s, 1:environment }
                # insert intermediate state to consume continuation descriptor if method returned normally
                s = [ v,s]
                s = [ 8,s]
                # data needed for function evaluation that is immediately done by state 7
                s = [ None,s]                  # tail. no more things to add to the argument list
                s = [ [arguments[1]], s]            # arguments preceeding the v
                l = 7     # evaluate the function
                continue
            elif isinstance(func,types.FunctionType): # built-in function
                v = func(arguments,0,len(arguments))
                l,s = s[0],s[1]
                continue
            elif PAIR(func) and (func[0] is symbol_λ): # lambda function
                s = [environment,s]        # later, need to switch back to original environment
                s = [9,s]
                environment = func[1][0]    # use environment of the function definition
                parameters = func[1][1][0]  
                i = 1
                while PAIR(parameters):     # extend environment by parameters
                    if i>=len(arguments):
                        raise Exception("Too few arguments for function call")
                    environment = [ [ parameters[0], arguments[i] ], environment ]
                    parameters = parameters[1]
                    i=i+1
                v = func[1][1][1]
                l = 2              # evaluate the whole list
                continue  
            elif isinstance(func, dict):    # continuation descriptor                    
                cont = func[0]
                if cont is None:
                    raise Exception("Continuation can only be activated once");
                func[0] = None   # do not use again
                s = cont
                environment = func[1]
                v = arguments[1] if len(arguments)>1 else None
                l,s = s[0],s[1]
                continue
            else:
                raise Exception("Calling non-procedure")           
        elif l==8:      # intermediate state to consume unused continuation descriptor
            cc,s = s[0],s[1]
            if cc[0] is None:
                raise Exception("Continuation can only be activated once");
            cc[0] = None
            l,s = s[0],s[1]
            continue            
        elif l==9:      # intermediate state to switch back to a previous environment
            environment,s = s[0],s[1]
            l,s = s[0],s[1]
            continue
        else:         # after encountering '0' on the continuation stack       
            return v

### implementation as state machine with a linear stack
def evaluate_with_linear_stack(v):
    environment = None 
    s = [0]  # stack used by operations to know where to continue  
    l = 1  # initial state of the state machine
    while True:  # run until hitting the prepared '0' on the stack        
        if l==1:     # evaluate v and continue according to stack after that
            # symbol look-up, either local or global environments
            if SYMBOL(v):
                v = getvalue(v,environment)
                l = s.pop()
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
                    l = s.pop() 
                    continue
                elif head is symbol_lambda:   # define a lambda function
                    if not( PAIR(tail) and PAIR(tail[1]) and ONLYSYMBOLS(tail[0]) ):
                        raise Exception("Wrong syntax for 'lambda'")
                    v = [symbol_λ, [environment, [tail[0], tail[1] ]]]   
                    l = s.pop()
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
                    s.append(tail[1]) # list containing the true and false branches
                    s.append(4)       # where to continue after evaluating condition
                    v = tail[0]       # the condition needs to be evaluated first
                    l = 1
                    continue                    
                elif head is symbol_set:
                    if not (PAIR(tail) and SYMBOL(tail[0]) and PAIR(tail[1])):
                        raise Exception("Wrong syntax for 'set!'")
                    s.append(tail[0])    # the symbol that needs to be set
                    s.append(5)          # where to continue after evaluation
                    v = tail[1][0]
                    l = 1
                    continue
                elif head is symbol_let:
                    if not ( PAIR(tail) and PAIR(tail[1]) and PAIR(tail[0]) ):
                        raise Exception("Wrong syntax for 'let'")
                    vardef = tail[0][0]
                    if not ( PAIR(vardef) and PAIR(vardef[1]) and SYMBOL(vardef[0]) ):
                        raise Exception("Wrong syntax for variable declarator in 'let'")                    
                    s.append(tail[1])     # expressions to be evaluated later with the new bindings
                    s.append(tail[0][1])  # list of remaining variable definition blocks, if any
                    s.append(vardef[0])   # symbol that will be added to environment
                    s.append(environment) # the environment (state 6 will not know if it was already extended)
                    s.append(6)           # second half of 'let'                      
                    v = vardef[1][0]      # expression, whose value will be used for the symbol
                    l = 1
                    continue
                # other functions evaluate all parameters before the call                
                else:  
                    s.append(0)     # number of arguments already on the stack
                    s.append(tail)  # tail
                    s.append(7)     # second state of general function argument evaluation
                    v = head
                    l = 1
                    continue
            # everything else just evaluates to itself
            else:
                l = s.pop()
                continue 
        elif l==2:     # evaluate all elements of a list in sequence, the last returns its value
            if PAIR(v[1]):      # not yet reached the last expression                    
                s.append(v[1])  # memorize remainder of the list to evaluate
                s.append(3)     # where to continue after evaluation
                v = v[0]        # what to evaluate
                l = 1
                continue
            else:   # last expression
                v = v[0]
                l = 1
                continue     # proper tail-end recursion   
        elif l==3:   # after evaluation of a list item
            v = s.pop()
            l = 2
            continue                
        elif l==4:   # second part of if
            tail = s.pop()
            if not (v is False):
                v = tail[0]     
                l = 1
                continue    # proper tail-end recursion
            elif PAIR(tail[1]):
                v = tail[1][0]  
                l = 1
                continue    # proper tail-end recursion
            else:
                v = None    # evaluates to None if condition is false and no else branch
                l = s.pop()
                continue
        elif l==5:   # second part of set!            
            sym = s.pop()
            setvalue(sym,v,environment)
            v = None
            l = s.pop()
            continue
        elif l==6:   # second part of let
            newenvironment = s.pop()# possibly already extended environment
            sym = s.pop()           # the symbol that is set
            varlist = s.pop()       # list of the remaining variable definition blocks 
                                    # list of expressions to be evaluated remains on the stack            
            newenvironment = [ [sym, v], newenvironment] # extend the new environment
            if PAIR(varlist):  # have more variables to initialize
                vardef = varlist[0]
                varlist = varlist[1]
                if not ( PAIR(vardef) and PAIR(vardef[1]) and SYMBOL(vardef[0]) ):
                    raise Exception("Wrong syntax for variable declarator in 'let'")
                s.append(varlist)        # remaining variable definition blocks    
                s.append(vardef[0])      # symbol that will be added to environment
                s.append(newenvironment) # the extended environment
                s.append(6)              # second half of 'let'                      
                v=vardef[1][0]
                l = 1
                continue
            else:
                v = s.pop()           # list of expressions to be evaluated is finally taken from stack
                s.append(environment) # insert intermediate state to restore environment later
                s.append(9)
                environment = newenvironment
                l = 2
                continue
        elif l==7:    # second part of general function evaluation
            tail = s.pop()
            numargs = s.pop()+1   # number of arguments including the function itself
            s.append(v)   # put additional argument directly on the stack
            # if need to evaluate more arguments
            if PAIR(tail):
                s.append(numargs)
                s.append(tail[1])
                s.append(7);
                v = tail[0]
                l = 1
                continue
            # where the arguments are located on the stack
            start = len(s) - numargs  
            # seperate out the function object
            func = s[start] 
            # call the function
            if func is builtin_eval:    # built-in function with special handling
                if numargs<2:
                    raise Exeption("'eval' expects 1 argument")
                v = s[start+1]
                for _ in range(numargs):
                    s.pop()
                l = 1   # evaluate again
                continue
            elif func is builtin_callcc:
                if numargs<2:
                    raise Exception("'call/cc' expects 1 argument")
                calltarget = s[start+1]    # what to call
                for _ in range(numargs):
                    s.pop()
                # transform the current stack to a scheme list for later use (clearing the stack in the process)
                storedstack = None
                while len(s)>0:
                    storedstack = [s.pop(), storedstack]
                # make continuation descriptor, which will also be last argument for the function call
                v = { 0:storedstack, 1:environment }
                # add state to the stack for calling the continuation
                s.append(v)
                s.append(8)
                # data needed for function evaluation that is immediately done by state 7
                s.append(calltarget)              # function to be called
                s.append(1)                       # the function is currently the only argument on the stack
                s.append(None)                    # tail. no more things to add to the argument list
                l = 7     # evaluate the function
                continue
            elif isinstance(func,types.FunctionType): # built-in function
                v = func(s, start, numargs)
                for _ in range(numargs):
                    s.pop()
                l = s.pop()
                continue
            elif PAIR(func) and (func[0] is symbol_λ): # lambda function
                originalenvironment = environment
                environment = func[1][0]    # use environment of the function definition
                parameters = func[1][1][0]  
                i = 1
                while PAIR(parameters):     # extend environment by parameters
                    if i>=numargs:
                        raise Exception("Too few arguments for function call")
                    environment = [ [ parameters[0], s[start+i] ], environment ]
                    parameters = parameters[1]
                    i=i+1
                for _ in range(numargs):
                    s.pop()                    
                v = func[1][1][1]
                s.append(originalenvironment)       # later, need to switch back to original environment
                s.append(9)
                l = 2              # evaluate the whole list
                continue  
            elif isinstance(func, dict):    # continuation descriptor    
                cont = s[start]
                v = s[start+1] if numargs>=2 else None                
                storedstack = cont[0]
                environment = cont[1]
                if storedstack is None:
                    raise Exception("Continuation can only be activated once")
                cont[0] = None
                s.clear()  # restore stack from stored data
                while not (storedstack is None):
                    s.append(storedstack[0])
                    storedstack = storedstack[1]
                l = s.pop()
                continue
            else:
                raise Exception("Calling non-procedure")
        elif l==8:      # state on bottom of stack to activate a continuation
            cont = s.pop()
            storedstack = cont[0]
            if storedstack is None:
                raise Exception("Continuation can only be activated once")
            cont[0] = None
            s.clear()     # restore stack from stored data
            while not (storedstack is None):
                s.append(storedstack[0])
                storedstack = storedstack[1]
            l = s.pop()
            continue
        elif l==9:      # intermediate state to switch back to a previous environment
            environment = s.pop()
            l = s.pop()
            continue
        elif l==0:      # after encountering '0' on the continuation stack     
            return v
        else:           # after encountering some other values, this means the continuation stack is broken
            raise Exception("Continuation can only be activated once")    

# decide on an evaluation engine
#evaluate = evaluate_with_generators  
#evaluate = evaluate_with_stack_as_pairs
evaluate = evaluate_with_linear_stack
main()
