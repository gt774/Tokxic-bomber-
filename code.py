#!/usr/bin/env python3
"""
Nur's Interpreter (Stable + Functions)

Features:
- Safe math parsing with sympy
- Formula library (physics, chemistry, math, biology, logic)
- Script mode (run <file>)
- Save/Load variables (JSON)
- User-defined functions (def ... end, call ...)
- Differentiation, Integration, Equation solving
- Stats & History (exportable)
"""

import shlex, time, json, os, math
from collections import Counter
from datetime import datetime

try:
    import sympy as sp
except Exception:
    sp = None

# ---------------- Session ----------------
SESSION = {
    "total": 0,
    "success": 0,
    "errors": 0,
    "commands": Counter(),
    "history": []
}

def timestamp():
    return datetime.utcnow().isoformat() + "Z"

def update_stats(cmd, ok=True, output=None):
    SESSION["total"] += 1
    if ok: SESSION["success"] += 1
    else: SESSION["errors"] += 1
    SESSION["commands"][cmd] += 1
    SESSION["history"].append((timestamp(), cmd, output))

def clean_out(res):
    if sp and isinstance(res, sp.Basic):
        return str(res)
    if isinstance(res, float) and res.is_integer():
        return str(int(res))
    return str(res)

# ---------------- Safe Eval ----------------
def safe_eval(expr, vars_):
    try:
        if sp:
            locs = {}
            for k, v in vars_.items():
                if isinstance(v, (int, float, bool)):
                    locs[k] = sp.N(v)
                elif isinstance(v, sp.Basic):
                    locs[k] = v
                else:
                    locs[k] = sp.Symbol(k)
            return sp.sympify(expr, locals=locs)
        else:
            ctx = {n: getattr(math, n) for n in dir(math) if not n.startswith("_")}
            ctx.update({"pi": math.pi, "e": math.e})
            ctx.update({k: v for k, v in vars_.items() if isinstance(v, (int, float))})
            return eval(expr, {"__builtins__": None}, ctx)
    except Exception as e:
        raise ValueError(f"Eval error: {e}")

# ---------------- Formula Library ----------------
def formula(name, args):
    try:
        if name == "force": return f"F={args['m']*args['a']} N"
        if name == "work": return f"W={args['f']*args['d']} J"
        if name == "power": return f"P={args['W']/args['t']} W"
        if name == "velocity": return f"v={args['s']/args['t']} m/s"
        if name == "accel": return f"a={(args['v']-args['u'])/args['t']} m/s²"
        if name == "ke": return f"KE={0.5*args['m']*args['v']**2} J"
        if name == "pe": return f"PE={args['m']*9.8*args['h']} J"
        if name == "ohm":
            V,I,R=args.get("V"),args.get("I"),args.get("R")
            if V and I: return f"R={V/I} Ω"
            if V and R: return f"I={V/R} A"
            if I and R: return f"V={I*R} V"
            return "Need any 2 of V,I,R"
        if name == "coulomb": return f"F={8.99e9*args['q1']*args['q2']/args['r']**2} N"
        if name == "wave": return f"v={args['f']*args['λ']} m/s"
        if name == "emc2": return f"E={args['m']*(3e8)**2} J"
        if name == "lens":
            u,v,f=args.get("u"),args.get("v"),args.get("f")
            if u and v: return f"f={1/(1/u+1/v)}"
            if u and f: return f"v={1/(1/f-1/u)}"
            if v and f: return f"u={1/(1/f-1/v)}"
            return "Need any 2 of u,v,f"

        if name=="ideal_gas": 
            P,V,n,T,R=args.get("P"),args.get("V"),args.get("n"),args.get("T"),8.314
            if P and V and n: return f"T={P*V/(n*R)} K"
            if P and V and T: return f"n={P*V/(R*T)} mol"
            if V and n and T: return f"P={n*R*T/V} Pa"
            if P and n and T: return f"V={n*R*T/P} m³"
            return "Need 3 of P,V,n,T"
        if name=="molarity": return f"M={args['n']/args['V']} mol/L"
        if name=="density": return f"ρ={args['m']/args['V']} kg/m³"

        if name=="area_circle": return f"A={math.pi*args['r']**2}"
        if name=="volume_sphere": return f"V={(4/3)*math.pi*args['r']**3}"
        if name=="prob": return f"P={args['f']/args['t']}"

        if name=="photo": return "6CO₂+6H₂O→C₆H₁₂O₆+6O₂"
        if name=="resp": return "C₆H₁₂O₆+6O₂→6CO₂+6H₂O+ATP"
        if name=="bmi": return f"BMI={args['m']/(args['h']**2)}"

        return f"Unknown formula '{name}'"
    except Exception as e:
        return f"Formula error: {e}"

# ---------------- Interpreter Core ----------------
def execute(line, ctx):
    line=line.strip()
    if not line: return
    try: parts=shlex.split(line)
    except: parts=line.split()
    if not parts: return
    cmd=parts[0].lower()

    # exit
    if cmd in ("q","quit","exit"):
        print("-> Bye"); update_stats(cmd,True,"exit"); return "EXIT"

    # variable
    if cmd=="let":
        if len(parts)<3: return print("-> Usage: let name value")
        name,val=parts[1]," ".join(parts[2:])
        try:
            v=safe_eval(val,ctx["vars"])
            ctx["vars"][name]=v
            out=f"{name}={clean_out(v)}"
            print("->",out); update_stats(cmd,True,out)
        except Exception as e:
            out=f"Let error: {e}"; print("->",out); update_stats(cmd,False,out)

    # say
    elif cmd=="say":
        txt=" ".join(parts[1:])
        try: out=clean_out(safe_eval(txt,ctx["vars"]))
        except: out=txt
        print("->",out); update_stats(cmd,True,out)

    # calc
    elif cmd=="calc":
        expr=" ".join(parts[1:])
        try: res=safe_eval(expr,ctx["vars"]); out=clean_out(res)
        except Exception as e: out=f"Calc error: {e}"
        print("->",out); update_stats(cmd,not out.startswith("Calc"),out)

    # formula
    elif cmd=="formula":
        name=parts[1] if len(parts)>1 else None
        kv={}; 
        for p in parts[2:]:
            if "=" in p:
                k,v=p.split("=",1)
                try: kv[k]=float(v)
                except: kv[k]=v
        out=formula(name,kv); print("->",out); update_stats(cmd,True,out)

    # diff
    elif cmd=="diff" and sp:
        expr=parts[1]; var=parts[2] if len(parts)>2 else "x"
        try: res=sp.diff(sp.sympify(expr),var); out=f"d/d{var} {expr}={res}"
        except Exception as e: out=f"Diff error:{e}"
        print("->",out); update_stats(cmd,True,out)

    # integrate
    elif cmd=="integrate" and sp:
        expr=parts[1]; var=parts[2] if len(parts)>2 else "x"
        try: res=sp.integrate(sp.sympify(expr),var); out=f"∫{expr} d{var}={res}+C"
        except Exception as e: out=f"Int error:{e}"
        print("->",out); update_stats(cmd,True,out)

    # solve
    elif cmd=="solve" and sp:
        expr=" ".join(parts[1:])
        try: sol=sp.solve(sp.sympify(expr)); out=f"Solutions:{sol}"
        except Exception as e: out=f"Solve error:{e}"
        print("->",out); update_stats(cmd,True,out)

    # function define
    elif cmd=="def":
        fname=parts[1]
        params=[]
        if "(" in fname and fname.endswith(")"):
            base,par=fname.split("(",1)
            fname=base; params=par[:-1].split(",") if par[:-1] else []
        body=[]
        print(f".. Defining {fname} (end with 'end')")
        while True:
            ln=input(".. ")
            if ln.strip()=="end": break
            body.append(ln)
        ctx["funcs"][fname]={"params":params,"body":body}
        print(f"-> Function '{fname}' saved with {len(body)} lines")

    # function call
    elif cmd=="call":
        fname=parts[1]
        f=ctx["funcs"].get(fname)
        if not f: print("-> No such function"); return
        args=parts[2:]
        local=dict(ctx["vars"])
        for p,a in zip(f["params"],args):
            try: local[p]=safe_eval(a,ctx["vars"])
            except: local[p]=a
        for line in f["body"]:
            execute(line,{"vars":local,"funcs":ctx["funcs"]})

    # history
    elif cmd=="history":
        for i,(ts,c,o) in enumerate(SESSION["history"][-20:],1):
            print(f"{i}. [{ts}] {c}->{o}")

    # stats
    elif cmd=="stats":
        print("-> Stats:",SESSION)

    else:
        print("-> Unknown command")
        update_stats(cmd,False,"unknown")

# ---------------- Main ----------------
def repl():
    ctx={"vars":{},"funcs":{}}
    print("=== Nur's Interpreter === (type 'quit' to exit)")
    while True:
        try: line=input(">> ")
        except (EOFError,KeyboardInterrupt): break
        r=execute(line,ctx)
        if r=="EXIT": break

if __name__=="__main__":
    repl()