import { clamp, roundNumber } from "@screenx/core/utils.js"

// Provides safe simple expression evalutator
// Same thing is implemented in Python in screenx/expr_evaluator.py
// make sure to change both implementations when changing this file
//
// intentional differences: Python supports named arguments

function tokenize(expr) {
    // * multi-whitespace
    // * enumerated multi-char operators (**)
    // * single-char tokens
    // * floating-point number
    const re = /(\s+|[*][*]|\W|\d+(?:[.]\d+)?(?:e-?\d+)?)/
    return expr.split(re).filter(a => a.trim() != '')
}

function makeScanner(tokens) {
    let i = 0
    function matches(pattern) {
        if (i >= tokens.length) return false

        if (typeof pattern == "string") {
            return tokens[i] == pattern
        } else if (pattern instanceof RegExp) {
            const match = pattern.exec(tokens[i])
            return match && match.index == 0 && match[0].length == tokens[i].length
        } else {
            return !! pattern(tokens[i])
        }
    }
    return {
        peek() { return tokens[i] },
        isEnd() { return i >= tokens.length },
        consume() {
            i++
            return tokens[i - 1]
        },
        matches,
        match(pattern) {
            if (matches(pattern)) {
                i ++
                return true
            } else {
                return false
            }
        },
        assert(pattern, message) {
            if (!matches(pattern)) {
                message = message || `expected ${pattern}`
                throw new Error(`Error at token ${i} "${tokens[i] ?? 'end of expression'}": ${message}`)
            }
            i++
        }
    }
}

function runTopLevel(sc, v, f) {
    return runBinaryAdd(sc, v, f)
}

function runBinaryAdd(sc, v, f) {
    let res = runBinaryMul(sc, v, f)
    while (sc.matches(/[+-]/)) {
        const op = sc.consume()
        const res2 = runBinaryMul(sc, v, f)
        switch(op) {
            case "+":
                res = res + res2
                break
            case "-":
                res = res - res2
                break
            default: throw new Error(`?? ${op}`)
        } 
    }
    return res
}

function runBinaryMul(sc, v, f) {
    let res = runUnary(sc, v, f)
    while (sc.matches(/[/*]/)) {
        const op = sc.consume()
        const res2 = runUnary(sc, v, f)
        switch(op) {
            case "*":
                res = res * res2
                break
            case "/":
                res = res / res2
                break
            default: throw new Error(`?? ${op}`)
        } 
    }
    return res
}

function runUnary(sc, v, f) {
    if (sc.match("+")) {
        return Number(runUnary(sc, v, f))
    }
    if (sc.match("-")) {
        return - runUnary(sc, v, f)
    }

    return runBinaryPow(sc, v, f)
}

function runBinaryPow(sc, v, f) {
    const res = runAtomic(sc, v, f)
    if (sc.match("**") || sc.match("^")) {
        const res2 = runBinaryPow(sc, v, f)
        return res ** res2
    }
    return res
}

function runAtomic(sc, v, f) {
    if (sc.match("(")) {
        const res = runTopLevel(sc, v, f)
        sc.assert(")")
        return res
    }

    if (sc.matches(/\d.*/)) {
        const token = sc.consume()
        return Number(token)
    }

    if (sc.matches(/\w+/)) {
        const name = sc.consume()
        if (sc.match("(")) {
            // function call
            if (!(name in f))
                throw new Error(`Function "${name}" does not exist (available functions: ${Object.keys(f).join(", ")})`)

            const args = []
            while (!sc.match(")")) {
                if (args.length > 0) {
                    sc.assert(",")
                }

                args.push(runTopLevel(sc, v, f))
            }
            return f[name](...args)
        } else {
            if (name in v) { return v[name] }
            throw new Error(`Variable "${name}" does not exist (available variables: ${Object.keys(v).join(", ")})`)
        }
    }

    sc.assert(() => false, `Expected atomic expression (number, variable, ...)`)
}

export const defaultFunctions = Object.freeze({
    dbg(...args) {
        console.log("DEBUG eval-expr: ", ...args)
        return args[0] ?? NaN
    },
    abs: Math.abs,
    roundNumber,
    round: Math.round,
    ceil: Math.ceil,
    floor: Math.floor,
    trunc: Math.trunc,
    clamp,
    min: Math.min,
    max: Math.max,
    sqrt: Math.sqrt,
    log: Math.log,
    log2: Math.log2,
    log10: Math.log10,
    exp: Math.exp,
    sign: Math.sign,
})

export function run(expr, variables = {}, functions = defaultFunctions) {
    const tokens = tokenize(expr)
    const sc = makeScanner(tokens)
    const res = runTopLevel(sc, variables, functions)
    if (!sc.isEnd()) {
        sc.assert(() => false, "expected end of expression")
    }
    return res
}

console.assert(2 == run("1+1"))
console.assert(2000 == run("20*abs(1+1-x)*10", {x: 12}))
console.assert(run("-2**2") == -4)
console.assert(run("-2^2") == -4)
console.assert(run("2**3**2") == 512)
