import axios from "axios";
import qs from "qs";
import { Cookies, copyToClipboard as QcopyToClipboard, scroll, colors} from 'quasar';
import { escapeHtml } from "@vue/shared"

const { getScrollTarget, setVerticalScrollPosition } = scroll;

export function hasKey(obj, key){
    return Object.prototype.hasOwnProperty.call(obj, key);
}

export function getDefault(obj, key, def){
    if(hasKey(obj, key)){
        return obj[key]
    }
    else{
        return def;
    }
}

function medianOfSorted(arr) {
    const count = arr.length
    const mid = Math.floor(count / 2)
    return count % 2 != 0 ? arr[mid]
                          : (arr[mid] + arr[mid - 1]) / 2
}

/** @param {number[] | Float64Array | Float32Array | Int32Array} arr
 *  @returns {{
 *      mean: number | null
 *      median: number | null
 *      std: number | null
 *      mad: number | null
 *      min: number | null
 *      max: number | null
 *      count: number
 *  }}
 */
export function calcStats(arr, includeMad=true){
    // be a bit careful about load times of large experiments when editing this
    //    https://jsperf.app/piwaza/2, https://jsperf.app/haqawo
    // in short, we mainly want to call sort on Float64Array since it's way faster
    let valuesArray = new Float64Array(arr.length)
    let count = 0
    let sum = 0
    for (let i = 0; i < arr.length; i++) {
        const x = arr[i]
        if (x != null && Number.isFinite(x)) {
            valuesArray[count] = x
            sum += x
            count++
        }
    }
    if (count != valuesArray.length) {
        valuesArray = new Float64Array(valuesArray.buffer, 0, count) // non-copying slice
    }

    if (valuesArray.length <= 1){
        const x = valuesArray[0] ?? null
        return {mean: x, median: x, mad: null, std: null, min: x, max: x, count}
    }

    const mean = sum / count

    valuesArray.sort()
    const median = medianOfSorted(valuesArray)

    let varianceSum = 0
    let mad = null
    if (includeMad) {
        const medDeviations = new Float64Array(valuesArray.length)
        for (let i = 0; i < valuesArray.length; i++) {
            const x = valuesArray[i]
            medDeviations[i] = Math.abs(x - median)
            varianceSum += (x - mean) * (x - mean)
        }
        medDeviations.sort()
        mad = medianOfSorted(medDeviations)
    } else {
        for (let i = 0; i < valuesArray.length; i++) {
            const x = valuesArray[i]
            varianceSum += (x - mean) * (x - mean)
        }
    }

    return {
        mean,
        median,
        std: Math.sqrt(varianceSum / (count - 1)),
        mad,
        min: valuesArray[0],
        max: valuesArray[count - 1],
        count,
    }
}

export function median(arr){
    return calcStats(arr).median
}

export function average(values){
    let sum = 0
    let count = 0
    for (const x of values) {
        if (Number.isFinite(x)) {
            count++
            sum += x
        }
    }
    if(count == 0){
        return null;
    }
    return sum / count
}

export function stDev(values){
    const avg = average(values);
    if(avg == null){
        return null;
    }
    let varianceSum = 0
    let count = 0
    for (const x of values) {
        if (Number.isFinite(x)) {
            count++
            varianceSum += (x - avg) * (x - avg)
        }
    }
    return count <= 1 ? null : Math.sqrt(varianceSum / count)
}

export function sum(values){
    return values.reduce((a, b) => a + b, 0);
}

export function roundNumber(num, dec = 0) { // round number to specified number of decimal places
    if (num == null) return num
    return Math.round(num * 10**dec) / 10**dec;
}

export function floorNumber(num, dec = 0) { // round number to specified number of decimal places
    if (num == null) return num
    return Math.floor(num * 10**dec) / 10**dec;
}

export function ceilNumber(num, dec = 0) { // round number to specified number of decimal places
    if (num == null) return num
    return Math.ceil(num * 10**dec) / 10**dec;
}

export function presentFloat(num, digits=2, abbr_hn=true, abbr_ord=10){
    /*
        display float in a short nice form

        @num Number: number
        @digits Number: number of didgits

        return String: number repr
    */

    if(num === undefined || num === null){
        return null;
    }
    if(!isFinite(num) || num == 0){
        return String(num);
    }

    const np = parseFloat(num);
    if(isNaN(np)){
        return num;
    }

    let abbr = "";
    if(abbr_hn){
        if(Math.abs(num) >= abbr_ord * 1e6){
            num /= 1e6;
            abbr = " M";
        }
        else if(Math.abs(num) >= abbr_ord * 1e3){
            num /= 1e3;
            abbr = " k";
        }
    }

    let i = 0;
    let cnum = num;
    for(;;){
        if (Math.abs(cnum) > 1){
            break;
        }
        i++;
        cnum *= 10;
    }

    const round = roundNumber(num, i + digits);
    return (Math.abs(round) < 0.01 ? round.toExponential() : round) + abbr;
}

export function transpose(arr){
    /*
    Transposes 2D array

    http://stackoverflow.com/questions/17428587/transposing-a-2d-array-in-javascript
    */
    const newArray = arr[0].map(function(col, i) {
        return arr.map(function(row) {
            return row[i]
        })
    });
    return newArray;
}

export function shuffle(o){ // from http://dzone.com/snippets/array-shuffle-javascript
    for(let j, x, i = o.length; i; j = (Math.random() * i) | 0, x = o[--i], o[i] = o[j], o[j] = x);
    return o;
}

/** Like Array.filter, but returns a tuple of two arrays: [filterWasTrue, filterWasFalse]
 *  @template T
 *  @template {Iterable<T>} TArr
 *  @param {TArr} xs The input array
 *  @param {(x: T, index: number, xs: TArr) => unknown} predicate Filtering condition: if truthy value is returned, the element is placed in the first partition
 *  @returns {[T[], T[]]}
 */
export function partition(xs, predicate) {
    const pTrue = [], pFalse = []
    let i = 0
    for (const x of xs) {
        if (predicate(x, i, xs)) {
            pTrue.push(x)
        } else {
            pFalse.push(x)
        }
        i++
    }
    return [pTrue, pFalse]
}

// https://stackoverflow.com/questions/23917074/javascript-flooring-number-to-order-of-magnitude
export function orderOfMagnitude(n){
    return Math.floor(Math.log(n) / Math.LN10 + 1e-9);
}

class ElmCoords{

    static shiftPattern = String.raw`(?:(\+|-)(\d+))`;
    static vPattern = String.raw`(top|middle|bottom)${ElmCoords.shiftPattern}?`;
    static hPattern = String.raw`(left|middle|right)${ElmCoords.shiftPattern}?`;
    static posPattern = new RegExp(String.raw`${ElmCoords.vPattern} ${ElmCoords.hPattern}`);

    constructor(pos, elm){
        this.elm = elm;
        if(pos == "center"){
            pos = "middle middle";
        }
        const match = pos.match(ElmCoords.posPattern)
        if(!match){
            throw `Invalid position '${pos}'`
        }

        const [, v, vsg, vs, h, hsg, hs] = match;

        this.v = v;
        this.vs = parseInt(vs || 0);
        if(vsg == "-"){
            this.vs *= -1;
        }

        this.h = h;
        this.hs = parseInt(hs || 0);
        if(hsg == "-"){
            this.hs *= -1;
        }
    }

    coords(){
        let y = 0;
        if(this.v == "bottom"){
            y += this.elm.offsetHeight;
        }
        else if(this.v == "middle"){
            y += this.elm.offsetHeight / 2;
        }
        y += this.vs;

        let x = 0;
        if(this.h == "right"){
            x += this.elm.offsetWidth;
        }
        else if(this.h == "middle"){
            x += this.elm.offsetWidth / 2;
        }
        x += this.hs;

        return [x, y];
    }
}


class Position{
    constructor(elm, self, to, anchor){
        this.to = to;
        this.elm = elm;
        this.elmc = new ElmCoords(self, elm);
        this.toc = new ElmCoords(anchor, to);
    }

    _position(){
        let [tx, ty] = this.toc.coords();
        const co = this.to.getBoundingClientRect();
        tx += co.left;
        ty += co.top;
        let [ax, ay] = this.elmc.coords();
        return {left: tx - ax, top: ty - ay};
    }

    position(){
        const ww = window.innerWidth;
        const wh = window.innerHeight;
        let res = this._position();
        let recalc = false;
        if(res.left < 0){
            this.toc.h = "right";
            this.elmc.h = "left";
            recalc = true;
        }
        else if(res.left + this.elm.offsetWidth > ww){
            this.toc.h = "left";
            this.elmc.h = "right";
            recalc = true;
        }

        if(res.top < 0){
            this.toc.v = "bottom";
            this.elmc.v = "top";
            recalc = true;
        }
        else if(res.top + this.elm.offsetHeight > wh){
            this.toc.v = "top";
            this.elmc.v = "bottom";
            recalc = true;
        }
        if(recalc){
            return this._position();
        }
        else{
            return res;
        }
    }
}


export function position(settings){
    const opts = {
        anchor: "bottom right",
        self: "top left",
        elm: null,
        to: null,
    }

    for(const s of Object.keys(settings)){
        opts[s] = settings[s];
    }
    if(opts.elm === null || opts.to === null){
        throw "'elm' and 'to' options must be set"
    }
    const pos = new Position(opts.elm, opts.self, opts.to, opts.anchor);
    return pos.position();
}

class FakeToElement extends HTMLElement{
    constructor(){
        super();
        this.rect = null;
        this.wrapper = null;
        this.dx = null;
        this.dy = null;
        this._width = null;
        this._height = null;
    }

    get wrt(){
        return this.wrapper?.offsetTop;
    }

    get wrl(){
        return this.wrapper?.offsetLeft;
    }

    get offsetTop(){
        return this.wrt + this.dy;
    }

    get offsetLeft(){
        return this.wrl + this.dx;
    }

    get offsetWidth(){
        return this._width;
    }

    get offsetHeight(){
        return this._height;
    }

    get offsetParent(){
        return this.wrapper.offsetParent;
    }

    closest(selectors){
        return this.wrapper.closest(selectors);
    }

    contains(target){
        return false
    }

    getBoundingClientRect(){
        const rect = this.wrapper.getBoundingClientRect();
        return {
            x: rect.x + this.dx,
            y: rect.y + this.dy,
            left: rect.x + this.dx,
            top: rect.y + this.dy,
            width: this._width,
            height: this._height,
            bottom: rect.y + this.dy + this._height,
            right: rect.x + this.dx + this._width,
        };

    }
}

window.customElements.define('fake-to-element', FakeToElement);


export function fakeTo(wrapper, dx, dy, width, height){
    /*
    Creates 'fake element' for the need of positioning. Comes in handy when we need to position something
    to some non-HTML, e.g. canvas.

    @wrapper - wrapper HTML element
    @dx - X axis shift relative to wrapper element
    @dy - Y axis shift relative to wrapper element
    @width: fake element width
    @height: fake element height
    */

    const res = document.createElement("fake-to-element");
    res.wrapper = wrapper;
    res.dx = dx;
    res.dy = dy;
    res._width = width;
    res._height = height;
    return res;
}

function shouldRetryHttp(e) {
    if (e.isAxiosError) {
        const status = e.status
        return status == null || status == 408 || status == 409 || status == 425 || status == 499 || status == 429 || status >= 500
    }
    return true
}

export class BigRequest{
    constructor(){
        this.arrayLimit = 50;
        this.arraysLimit = {};
        this.url = "";
        this.urlPomise = urls("bigrequest").then(url=>{
            this.url = url;
        })
    }

    async send(data, userdata=null, retries=5, retryDelay=500){
        await this.urlPomise;
        let dir, cfg = userdata || {};
        const csrfmiddlewaretoken = Cookies.get("csrftoken");

        function promiseRetry(fc, shouldRetry = shouldRetryHttp){
            let attempt = 0;
            return new Promise(function(resolve, reject){
                async function run(){
                    try{
                        resolve(await fc());
                    }
                    catch(e){
                        attempt++;
                        if(attempt >= retries || !shouldRetry(e)){
                            reject(e)
                        }
                        else{
                            console.log("Retrying", e)
                            setTimeout(run, retryDelay);
                        }
                    }

                }

                run();
            });
        }

        dir = (await promiseRetry(
            ()=>axios.get(this.url, {
                params: {
                    ...(cfg || {}), init: 1,
                },
                timeout: 5000,
            })
        )).data.dir


        cfg.dir = dir;
        const promises = [];

        const sendBatch = (arr, idx, key)=>{
            return axios.post(
                this.url,
                {
                    key: `_list_${idx}_${key}`,
                    data: arr,
                    ...cfg
                }, {
                    timeout: 10000,
                    headers: {
                        "X-CSRFToken": csrfmiddlewaretoken
                    }
                }
            );
        }



        for(const key of Object.keys(data)){
            const val = data[key];
            if(val && val.constructor === Array){
                const limit = this.arraysLimit[key] || this.arrayLimit;
                let idx = 0;
                let arrayBatch = [];
                for(const a of val){
                    arrayBatch.push(a);
                    if(arrayBatch.length >= limit){
                        promises.push(
                            promiseRetry(()=>sendBatch(arrayBatch, idx, key))

                        );
                        arrayBatch = [];
                        idx++;
                    }
                }
                if(arrayBatch.length){
                    promises.push(
                        promiseRetry(()=>sendBatch(arrayBatch, idx, key))
                    );
                }
            }
            else{
                promises.push(
                    promiseRetry(
                        ()=>axios.post(
                            this.url,
                            {
                                key,
                                data: val,
                                ...cfg,
                            }, {
                                timeout: 10000,
                                headers: {
                                    "X-CSRFToken": csrfmiddlewaretoken
                                },
                            }
                        )
                    )

                );
            }
        }
        const ret = await Promise.allSettled(promises);

        const revert = async ()=>{
            const _revert = ()=>{
                return axios.delete(this.url, {
                    headers: {
                        "X-CSRFToken": csrfmiddlewaretoken
                    },
                    data: {
                        dir
                    },
                    timeout: 10000,
                });
            }
            try{
                const res = await _revert();
            }
            catch(e){
                let i = 0;
                const interval = setInterval(async function(){
                    if(i >= 10){
                        clearInterval(interval);
                    }
                    i += 1;
                    try{
                        await _revert();
                        clearInterval(interval);
                    }
                    catch(e){

                    }
                }, 1000)
            }
        }

        if(ret.filter(p=>p.status != "fulfilled").length > 0){
            await promiseRetry(revert);
            throw "Data integrity error";
        }
        if(userdata){
            try{
                promiseRetry(
                    ()=>axios.post(
                        this.url,
                        {
                            finish: 1,
                            ...cfg,
                        }, {
                            timeout: 5000,
                            headers: {
                                "X-CSRFToken": csrfmiddlewaretoken
                            }
                        }
                    )
                )
            }
            catch(e){
                await promiseRetry(revert);
                throw "Data integrity error";
            }
        }
        return dir;
    }

    async receive(userdata){
        await this.urlPomise;
        const keys = (await axios.get(this.url, {
            params: {
                ...userdata
            }
        })).data.keys;
        const array_re = /_list_(\d+)_(.+)/
        const res = {}, arrays = new DefaultDict(Array);
        const promises = [];
        for(const key of keys){
            promises.push(
                axios.get(this.url, {
                    params: {
                        ...userdata,
                        key,
                    }
                })
            )
        }

        const resps = await Promise.allSettled(promises);
        if(resps.filter(r=>r.status != "fulfilled").length > 0){
            return null;
        }
        for(const resp of resps){
            const key = resp.value.config.params.key;
            const value = resp.value.data.data;
            const amatch = key.match(array_re);
            if(amatch){
                const [, idx, name] = amatch;
                arrays[name].push({
                    idx, value
                });
            }
            else{
                res[key] = value;
            }
        }
        for(const arrayKey of Object.keys(arrays)){
            const arrayParts = arrays[arrayKey];
            arrayParts.sort((a, b)=>{
                return a.idx - b.idx;
            });
            const resArray = [];
            for(const arrayPart of arrayParts){
                resArray.push(...arrayPart.value);
            }
            res[arrayKey] = resArray;
        }
        return res
    }
}


// https://stackoverflow.com/a/44622467/1656353
export class DefaultDict{
    constructor(defaultInit){
        return new Proxy({}, {
            get(target, name){
                if(hasKey(target, name)){
                    return target[name];
                }
                else{
                    if(typeof defaultInit === 'function'){
                        let iv;
                        if(defaultInit.constructor === Function){
                            iv = defaultInit();
                        }
                        else{
                            iv = new defaultInit().valueOf();
                        }
                        return target[name] = iv;
                    }
                    else{
                        return defaultInit;
                    }
                }
            }

        })
    }
}

/** HTML escapes all parameters in the string template
 *  Usage: safeHtml`<b>${something.name}</b>`
 *  @param strings {TemplateStringsArray}
 */
export function safeHtml(strings, ...args) {
    const result = []
    for (let i = 0; i < strings.length; i++) {
        result.push(strings[i])
        if (i < args.length) {
            result.push(escapeHtml(String(args[i])))
        }
    }
    return result.join('')
}

/** URL-encodes all parameters in the string template
 *  Usage: safeURI`/something/${param1}?query=${query}`
 *  @param strings {TemplateStringsArray}
 */
export function safeURI(strings, ...args) {
    const result = []
    for (let i = 0; i < strings.length; i++) {
        result.push(strings[i])
        if (i < args.length) {
            result.push(encodeURIComponent(String(args[i])))
        }
    }
    return result.join('')
}


const defaultVarPattern = /\{\{\s*([a-zA-Z_]+)\s*\}\}/g;

export function interpolateString(string, replaceMap, varPattern=null, htmlEscape=false){
    /*
        Interpolates string by replacing defined patterns with values form map or function

        @param string {String} - input string
        @param replaceMap {object} - object containing mapping of replacement or function
        @param varPattern [{String, RegExp}] - string or RegExp instance to find replace instances, default is eg. `{{ NAME }}`
        @param htmlEscape [{Boolean}] - wheter to HTML escape unmatched parts

        examples interpolateString("Hello {{ VAR }}!", {VAR: 'World'}) -> "Hello World!"

    */
    if(varPattern === null){
        varPattern = defaultVarPattern;
    }
    if(varPattern.constructor === String){
        varPattern = new RegExp(varPattern);
    }

    const resultParts = []

    let ix = 0
    for(const match of string.matchAll(varPattern)){
        let notMatchPart = string.substring(ix, match.index);
        if(htmlEscape){
            notMatchPart = escapeHtml(notMatchPart);
        }
        resultParts.push(notMatchPart);

        let resVal;
        let toReplace = match[0];
        if(match.length > 1){ // if grouping was used, take only grouped value
            for(let i=1; i<match.length; i++){
                if(match[i]){
                    toReplace = match[i];
                    break;
                }
            }
        }
        if(replaceMap.constructor === Function){
            resVal = replaceMap(toReplace);
        }
        else{
            resVal = replaceMap[toReplace] || "";
        }
        resultParts.push(resVal);

        ix = match.index + match[0].length;
    }

    resultParts.push(string.substring(ix))
    return resultParts.join("")

}


/**
Wraps 'terms' hits in 'label' in HTML tags
@param label {string} - label to highlight
@param terms {string[]} - query array
@param wrap {(x: string) => string} - callable that takes matched part of label and returns it wrapped in an HTML tag (the function is responsible for HTML escaping)
*/
export function highlight(label, terms, wrap=(x)=> safeHtml`<span class='highlight'>${x}</span>`){
    const terms_esc = [];

    // escape special characters that user may hav entered into search
    // https://stackoverflow.com/questions/3446170/escape-string-for-use-in-javascript-regex
    for(const t of terms){
        if (t) {
            terms_esc.push(t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
        }
    }

    if (terms_esc.length == 0) {
        return escapeHtml(label);
    }

    const re = new RegExp(terms_esc.join('|'), "gi");
    return interpolateString(label, wrap, re, true);
    // const result_parts = []

    // let ix = 0
    // for (const match of label.matchAll(re)) {
    //     result_parts.push(escapeHtml(label.substring(ix, match.index)))

    //     result_parts.push(wrap(match[0]))

    //     ix = match.index + match[0].length
    // }

    // result_parts.push(label.substring(ix))
    // return result_parts.join("")
}



const URLS_CACHE = {};

function encodeUrl(url){
    let name, args, kwargs;
    if(url.constructor === String){
        name = url;
    }
    else{
        [name, args, kwargs] = url;
    }
    const argsStr = args && args.length ? args.join("__") : null;
    let kwargsStr = null;
    if(kwargs && Object.keys(kwargs).length){
        kwargsStr = []
        for(const k of Object.keys(kwargs)){
            const v = kwargs[k];
            kwargsStr.push(`${k}:${v}`);
        }
        kwargsStr = kwargsStr.join("__");
    }
    const res = [name];
    if(argsStr){
        res.push(argsStr);
    }
    if(kwargsStr){
        res.push(kwargsStr);
    }

    return res.join("__");
}

/** @overload
  * @param {string} urlsArray
  * @param {string[] | null} [args=null]
  * @param {Record<string, string> | null} [kwargs=null]
  * @returns {Promise<string>} */

/** @overload
  * @param {(string | [string, string[]] | [string, string[] | null, Record<string, string> | null])[]} urlsArray
  * @returns {Promise<string[]>} */

/** @param {string | (string | [string, string[]] | [string, string[] | null, Record<string, string> | null])[]} urlsArray
  * @param {string[] | null} args
  * @param {Record<string, string> | null} kwargs
  * @returns {Promise<string | string[]>} */
export async function urls(urlsArray, args=null, kwargs=null){
    /*
        Get URLs from server (like Django's reverse)
        Can be used for single URL: urls(namespace:url-name)
        or single with parameters urls(namespace:url-name, ['argParam1', 'argParam2'], {paramName: 'paramVal'})

        or in array, you can combine with or without params:

        urls([
            'url:with-no-params',
            ['url:with-params', ['param']]
        ])
    */
    const toGet = [];
    const resolves = [];
    let single = false;
    if(urlsArray.constructor == String){
        urlsArray = [[urlsArray, args, kwargs]];
        single = true;
    }
    for(let u of urlsArray){
        const cu = encodeUrl(u);
        if(!hasKey(URLS_CACHE, cu)){
            URLS_CACHE[cu] = new Promise((resolve)=>{
                resolves.push(resolve);
            });

            toGet.push(u);
        }
    }
    if(toGet.length){
        axios.get("/get_urls", {
            params: {
                urls: JSON.stringify(toGet),
            }
        }).then(resp=>{
            let i = 0;
            for(const u of resp.data.urls){
                resolves[i](u);
                i++;
            }
        });

    }

    const promises = [];
    for(const u of urlsArray){
        promises.push(URLS_CACHE[encodeUrl(u)]);
    }
    const ret = await Promise.all(promises);
    let i = 0;
    for(const r of ret){
        if(r === null){
            console.error(`No URL found for ${urlsArray[i]}`);
        }
        i++;
    }
    if(single){
        return ret[0];
    }
    return ret;

}

export async function browseCfg(name){
    return (await axios(await urls(`${name}:get-cfg`))).data;
}

export function isObject(object) {
    return object != null && object.constructor === Object;
}

export function isDeepEqual(object1, object2) {
    const ot1 = object1 === null ? null : object1.constructor;
    const ot2 = object2 === null ? null : object2.constructor;
    if(ot1 !== ot2){
        return false;
    }
    if (isObject(object1) && isObject(object2)) {
        const objKeys1 = Object.keys(object1);
        const objKeys2 = Object.keys(object2);

        if (objKeys1.length !== objKeys2.length) {
            return false;
        } else {
            for (const key of objKeys1) {
                const value1 = object1[key];
                const value2 = object2[key];
                return isDeepEqual(value1, value2);
            }
            return true;
        }
    } else if (ot1 === Array){
        if(object1.length != object2.length){
            return false;
        }
        for(let i=0; i<object1.length; i++){
            if(object1[i] != object2[i]){
                return false;
            }
        }
        return true;
    } else if(ot1 === Set){
        return object1.isSubsetOf(object2) && object1.isSupersetOf(object2);
    }
    else if(ot1 === Map){
        const kc = isDeepEqual([...object1.keys()], [...object2.keys()]);
        if(kc){
            for(const [k, v] of object1.entries()){
                const res = isDeepEqual(v, object2.get(k));
                if(!res){
                    return false
                }
            }
            return true;
        }
        else{
            return false;
        }
    }
    return object1 === object2;
}

export function deepCopy(obj) {
    return JSON.parse(JSON.stringify(obj));
}


/** @param {Blob | MediaSource} blob
  * @param {string} fileName */
export function downloadFile(blob, fileName){
    // create file link in browser's memory
    const href = URL.createObjectURL(blob);

    downloadUrl(href, fileName)
    // clean up ObjectURL
    URL.revokeObjectURL(href);
}


export function downloadUrl(href, fileName = "") {
// https://stackoverflow.com/questions/41938718/how-to-download-files-using-axios
    const link = document.createElement('a');
    link.href = href;
    link.setAttribute('download', fileName)
    document.body.appendChild(link);
    link.click();
    // clean up "a" element
    document.body.removeChild(link);
}


export function keySort(getKey, reverse=false){
    function _sort(a, b){
        let k1 = getKey(a), k2 = getKey(b);
        if(!k1 || k1.constructor !== Array){
            k1 = [k1];
            k2 = [k2];
        }
        for(let i=0; i<k1.length; i++){
            const v1 = k1[i], v2 = k2[i];
            if(v1 < v2){
                return reverse ? 1 : -1
            }
            else if(v1 > v2){
                return reverse ? -1 : 1;
            }

        }
        return 0;
    }
    return _sort;
}

export async function copyToClipboard(text, otherFormats=null){
    if(navigator.clipboard !== void 0){
        if(!otherFormats){
            otherFormats = {}
        }
        otherFormats["text/plain"] = text;
        const ci = {};
        if(otherFormats){
            for(const k of Object.keys(otherFormats || {})){
                ci[k] = new Blob([otherFormats[k]], {type: k})
            }
        }
        await navigator.clipboard.write([new ClipboardItem(ci)]);
    }
    else{
        await QcopyToClipboard(text);
    }

}

export async function scrollToTarget(target, scrollTarget=null){
    const sc = scrollTarget === null ? getScrollTarget(target) : scrollTarget;
    // let offset = el.offsetTop;
    function scroll(){
        return new Promise(function(resolve){
            setTimeout(function(){
                setVerticalScrollPosition(sc, target.offsetTop);
                setTimeout(resolve, 50)
                // resolve();
            }, 50);
        })
    }

    // we gotta iterate because of the lazy loaded images above
    const diffs = []
    let diff = Math.abs((sc.pageYOffset || 0) - target.offsetTop);
    while(diff > 10){
        await scroll();
        diff = Math.abs(sc.pageYOffset - target.offsetTop);
        diffs.push(diff);
        if(
            diffs.length > 2 &&
            Math.abs(diffs[diffs.length - 2] - diff) < 10 &&
            Math.abs(diffs[diffs.length - 3] - diff) < 10
        ){
            break;
        }
        if(diffs.length > 10){
            break;
        }
    }
}

// https://stackoverflow.com/questions/43241174/javascript-generating-all-combinations-of-elements-in-a-single-array-in-pairs
export function getCombinations(valuesArray){
    const combi = [];
    let temp;
    const slent = Math.pow(2, valuesArray.length);

    for(let i=0; i<slent; i++){
        temp = [];
        for(let j=0; j<valuesArray.length; j++){
            if ((i & Math.pow(2, j))){
                temp.push(valuesArray[j]);
            }
        }
        if(temp.length > 0){
            combi.push(temp);
        }
    }

    combi.sort((a, b) => b.length - a.length);
    return combi;
}

export function getSettings(){
    const res = require("/config/settings");
    return res.default;
    // const default_settings = "@screenx/core/config/settings";
    // return require("@screenx/core/config/settings");
    // try{
    //     return require(process.env.VUE_APP_SETTINGS || default_settings).default;
    // }
    // catch(e){

    //     return require(default_settings).default
    // }
}

export function isDark(color){
    if(!color){
        return false;
    }
    const a = colors.textToRgb(color).a;
    return a !== undefined && a <= 65 ? false : colors.luminosity(color) <= 0.4;
}

/** Splits array into array of chunks of size maxSize
 *  @template T
 *  @param {T[]} array
 *  @param {number} maxSize
 *  @returns {T[][]} */
export function chunkArray(array, maxSize) {
    const count = Math.ceil(array.length / maxSize)
    const size = Math.ceil(array.length / count)
    const result = []
    for (let i = 0; i < count; i++) {
        result.push(array.slice(i * size, i * size + size))
    }
    return result
}

/** Applies Object.freeze recursively
 *  @template T
 *  @param {T} obj
 *  @returns {Readonly<T>} */
export function deepFreeze(obj) {
    if (Object.isFrozen(obj) || !obj || typeof obj != "object" ||
        ArrayBuffer.isView(obj)) // cannot be frozen
    {
        return obj
    }

    Object.freeze(obj)

    if (obj instanceof Map) {
        for (const elem of obj.values())
            deepFreeze(elem)
    }
    else if (obj[Symbol.iterator]) {
        for (const elem of obj)
            deepFreeze(elem)
    }
    else {
        for (const elem of Object.values(obj))
            deepFreeze(elem)
    }
    return obj
}

export function clamp(a, min, max) {
    if (a < min) return min
    if (a > max) return max
    return a
}

const siPrefixes = ['p', 'n', 'μ', 'm', '', 'k', 'M', 'G', 'T']
const siPrefixesOffset = siPrefixes.indexOf('')
const unitFixup = {
    'kg': [1e3, 'g'],
    'mol/l': [1, 'M'],
    'mg/ml': [1e-3, 'g/ml']
}

/** Formats number in SI units
 *  @param {number | null | undefined} num
 *  @param {string} unit
 *  @param {number} maximumSignificantDigits
 *  @return {{num: string, unit: string}} */
export function formatUnitCore(num, unit, maximumFractionDigits = 3, maximumSignificantDigits = 4) {
    if (num == null) return { num: '?', unit }
    if (!Number.isFinite(num) || num == 0) return { num: num.toLocaleString(), unit }
    if (unit in unitFixup) {
        num *= unitFixup[unit][0]
        unit = unitFixup[unit][1]
    }
    // prevent anomaly: 999.95 -> 1 000 instead of 1 K
    const rounded = Number(num.toPrecision(Math.min(maximumFractionDigits + 3, maximumSignificantDigits)))

    const orderUnbounded = Math.floor(Math.log10(Math.abs(rounded)) / 3)
    const order = clamp(orderUnbounded, -siPrefixesOffset, siPrefixes.length - siPrefixesOffset - 1)
    const prefix = siPrefixes[order + siPrefixesOffset]
    const adjusted = rounded * 1e-3 ** order
    return {
        num: adjusted.toLocaleString('mfe', { maximumFractionDigits, maximumSignificantDigits }),
        unit: `${prefix}${unit}`
    }
}
/** Formats number in SI units
 *  @param {number | null | undefined} num
 *  @param {string} unit
 *  @param {number} maximumSignificantDigits
 *  @return {string} */
export function formatUnit(num, unit, maximumFractionDigits = 3, maximumSignificantDigits = 4) {
    const r = formatUnitCore(num, unit, maximumFractionDigits, maximumSignificantDigits)
    return `${r.num} ${r.unit}`
}
