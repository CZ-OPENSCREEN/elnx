import {hasKey, average} from "./utils";


/**
 * A class to parse color values
 * @author Stoyan Stefanov <sstoo@gmail.com>
 * @link   http://www.phpied.com/rgb-color-parser-in-javascript/
 * @license Use it if you like it
 */

const SIMPLE_COLORS = { aliceblue: 'f0f8ff', antiquewhite: 'faebd7', aqua: '00ffff', aquamarine: '7fffd4', azure: 'f0ffff', beige: 'f5f5dc', bisque: 'ffe4c4', black: '000000', blanchedalmond: 'ffebcd', blue: '0000ff', blueviolet: '8a2be2', brown: 'a52a2a', burlywood: 'deb887', cadetblue: '5f9ea0', chartreuse: '7fff00', chocolate: 'd2691e', coral: 'ff7f50', cornflowerblue: '6495ed', cornsilk: 'fff8dc', crimson: 'dc143c', cyan: '00ffff', darkblue: '00008b', darkcyan: '008b8b', darkgoldenrod: 'b8860b', darkgray: 'a9a9a9', darkgreen: '006400', darkkhaki: 'bdb76b', darkmagenta: '8b008b', darkolivegreen: '556b2f', darkorange: 'ff8c00', darkorchid: '9932cc', darkred: '8b0000', darksalmon: 'e9967a', darkseagreen: '8fbc8f', darkslateblue: '483d8b', darkslategray: '2f4f4f', darkturquoise: '00ced1', darkviolet: '9400d3', deeppink: 'ff1493', deepskyblue: '00bfff', dimgray: '696969', dodgerblue: '1e90ff', feldspar: 'd19275', firebrick: 'b22222', floralwhite: 'fffaf0', forestgreen: '228b22', fuchsia: 'ff00ff', gainsboro: 'dcdcdc', ghostwhite: 'f8f8ff', gold: 'ffd700', goldenrod: 'daa520', gray: '808080', green: '008000', greenyellow: 'adff2f', honeydew: 'f0fff0', hotpink: 'ff69b4', indianred : 'cd5c5c', indigo : '4b0082', ivory: 'fffff0', khaki: 'f0e68c', lavender: 'e6e6fa', lavenderblush: 'fff0f5', lawngreen: '7cfc00', lemonchiffon: 'fffacd', lightblue: 'add8e6', lightcoral: 'f08080', lightcyan: 'e0ffff', lightgoldenrodyellow: 'fafad2', lightgrey: 'd3d3d3', lightgreen: '90ee90', lightpink: 'ffb6c1', lightsalmon: 'ffa07a', lightseagreen: '20b2aa', lightskyblue: '87cefa', lightslateblue: '8470ff', lightslategray: '778899', lightsteelblue: 'b0c4de', lightyellow: 'ffffe0', lime: '00ff00', limegreen: '32cd32', linen: 'faf0e6', magenta: 'ff00ff', maroon: '800000', mediumaquamarine: '66cdaa', mediumblue: '0000cd', mediumorchid: 'ba55d3', mediumpurple: '9370d8', mediumseagreen: '3cb371', mediumslateblue: '7b68ee', mediumspringgreen: '00fa9a', mediumturquoise: '48d1cc', mediumvioletred: 'c71585', midnightblue: '191970', mintcream: 'f5fffa', mistyrose: 'ffe4e1', moccasin: 'ffe4b5', navajowhite: 'ffdead', navy: '000080', oldlace: 'fdf5e6', olive: '808000', olivedrab: '6b8e23', orange: 'ffa500', orangered: 'ff4500', orchid: 'da70d6', palegoldenrod: 'eee8aa', palegreen: '98fb98', paleturquoise: 'afeeee', palevioletred: 'd87093', papayawhip: 'ffefd5', peachpuff: 'ffdab9', peru: 'cd853f', pink: 'ffc0cb', plum: 'dda0dd', powderblue: 'b0e0e6', purple: '800080', red: 'ff0000', rosybrown: 'bc8f8f', royalblue: '4169e1', saddlebrown: '8b4513', salmon: 'fa8072', sandybrown: 'f4a460', seagreen: '2e8b57', seashell: 'fff5ee', sienna: 'a0522d', silver: 'c0c0c0', skyblue: '87ceeb', slateblue: '6a5acd', slategray: '708090', snow: 'fffafa', springgreen: '00ff7f', steelblue: '4682b4', tan: 'd2b48c', teal: '008080', thistle: 'd8bfd8', tomato: 'ff6347', turquoise: '40e0d0', violet: 'ee82ee', violetred: 'd02090', wheat: 'f5deb3', white: 'ffffff', whitesmoke: 'f5f5f5', yellow: 'ffff00', yellowgreen: '9acd32'};
// Extended with HSV and RGBA
export class RGBColor{

    constructor(color_string){

        this.ok = false;

        // strip any leading #
        if (color_string.charAt(0) == '#') { // remove # if any
            color_string = color_string.substr(1,6);
        }

        color_string = color_string.replace(/ /g,'');
        color_string = color_string.toLowerCase();

        // before getting into regexps, try simple matches
        // and overwrite the input
        
        if(hasKey(SIMPLE_COLORS, color_string)){
            color_string = SIMPLE_COLORS[color_string];
        }

        // end of simple type-in colors

        // array of color definition objects
        const d = String.raw`\d{1,3}`, s = String.raw`[0-9\.]+`, f = String.raw`\d{1,3}(?:\.\d+)?`;
        const color_defs = [
            {
                re: /^rgb\s*\(\s*(${d})\s*,\s*(${d})\s*,\s*(${d})\s*\)$/,
                example: ['rgb(123, 234, 45)', 'rgb(255,234,245)'],
                process([r, g, b]){
                    return [
                        parseInt(r),
                        parseInt(g),
                        parseInt(b),
                        1
                    ];
                }
            },
            {
                re: /^rgba\s*\(\s*(${d})\s*,\s*(${d})\s*,\s*(${d})\s*,\s*(${s})\s*\)$/,
                example: ['rgba(123, 234, 45, 0.8)', 'rgb(255,234,245, .2)'],
                process([r, g, b, a]){
                    a = parseFloat(a);
                    if(isNaN(a) || a > 1 || a < 0){
                        return false;
                    }
                    return [
                        parseInt(r),
                        parseInt(g),
                        parseInt(b),
                        a,
                    ];
                }
            },
            {
                re: /^hsv\(\s*(${f})\s*,\s*(${f})\s*,\s*(${f})\s*\)$/,
                example: ['hsv(95, 80.8, 91.8)', 'hsv(329,8.2,100)'],
                process([h, s, v]){
                    let H = parseFloat(h), S = parseFloat(s) / 100, V = parseFloat(v)/100;
                    let C = V * S;
                    let X = C * (1 - Math.abs(((H / 60) % 2) - 1));
                    let m = V - C;

                    let rd, gd, bd;
                    if(H >= 0 && H < 60){
                        rd = C;
                        gd = X;
                        bd = 0;
                    }
                    else if(H >= 60 && H < 120){
                        rd = X;
                        gd = C;
                        bd = 0;
                    }
                    else if(H >= 120 && H < 180){
                        rd = 0;
                        gd = C;
                        bd = X;
                    }
                    else if(H >= 180 && H < 240){
                        rd = 0;
                        gd = X;
                        bd = C;
                    }
                    else if(H >= 240 && H < 300){
                        rd = X;
                        gd = 0;
                        bd = C;
                    }
                    else if(H >= 300 && H < 360){
                        rd = C;
                        gd = 0;
                        bd = X;
                    }
                    if(rd !== undefined && gd !== undefined && bd !== undefined){
                        return [
                            parseInt(255 * (rd + m)),
                            parseInt(255 * (gd + m)),
                            parseInt(255 * (bd + m)),
                            1,
                        ];
                    }
                    else{
                        return false;
                    }
                }
            },
            {
                re: /^(\w{2})(\w{2})(\w{2})$/,
                example: ['#00ff00', '336699'],
                process([r, g, b]){
                    return [
                        parseInt(r, 16),
                        parseInt(g, 16),
                        parseInt(b, 16),
                        1,
                    ];
                }
            },
            {
                re: /^(\w{1})(\w{1})(\w{1})$/,
                example: ['#fb0', 'f0f'],
                process([r, g, b]){
                    return [
                        parseInt(2 * r, 16),
                        parseInt(2 * g, 16),
                        parseInt(2 * b, 16),
                        1,
                    ];
                }
            }
        ];

        // search through the definitions to find a match
        for(const cd of color_defs){
            const re = cd.re;
            const processor = cd.process;
            const bits = re.exec(color_string);
            if(bits){
                bits.shift();
                const [r, g, b, a] = processor(bits);
                this.r = r;
                this.g = g;
                this.b = b;
                this.a = a;
                this.ok = true;
            }

        }
        // validate/cleanup values
        for(const ch of ['r', 'g', 'b']){
            this[ch] = (this[ch] < 0 || isNaN(this[ch])) ? 0 : ((this[ch] > 255) ? 255 : this[ch]);
        }
    }

    // some getters
    toRGB(){
        return `rgb(${this.r},${this.g},${this.b})`;
    }
    
    toRGBA(){
        return `rgba(${this.r},${this.g},${this.b},${this.a})`;
    }

    toHex(){
        const res = [];
        for(const ch of ['r', 'g', 'b']){
            let chv = this[ch].toString(16);
            if(chv.length == 1){
                chv = `0${chv}`;
            }
            res.push(chv);
        }
        return `#${res.join('')}`;
    }

    get hsVals(){
        const rd = this.r / 255;
        const gd = this.g / 255;
        const bd = this.b / 255;

        const max = Math.max(rd, gd, bd);
        const min = Math.min(rd, gd, bd);
        if(!this._hs){
            this._hs = {
                rd, gd, bd, min, max, d: max - min
            };
        }
        return this._hs;
    }

    get hue(){
        let H;
        const {gd, rd, bd, min, max, d} = this.hsVals;
        if(max == min){
            H = 0;
        }
        else if(max == rd && gd >= bd){
            H = 60 * ((gd - bd) / (d));
        }
        else if(max == rd && gd < bd){
            H = 60 * ((gd - bd) / (d)) + 360;
        }
        else if(max == gd){
            H = 60 * ((bd - rd)/(d)) + 120;
        }
        else if(max == bd){
            H = 60 * ((rd - gd)/(d)) + 240;
        }
        return H;
    }
    
    toHSVValues(toObject=false){
        const {max, d} = this.hsVals;
        const S = max == 0 ? 0 : 1- d;
        const V = max;
        if(toObject){
            return {
                h: this.hue,
                s: S,
                v: V
            }
        }
        return [this.hue, S, V];
    }

    toHSV(){
        const [H, S, V] = this.toHSVValues();
        return `hsv(${H},${S * 100},${V * 100})`;
    }

    toHSLValues(toObject=false){
        const {max, min, d} = this.hsVals;
        const L = (max + min) / 2;
        const S = d == 0 ? 0 : d / (1 - Math.abs(2 * L - 1));
        if(toObject){
            return {
                h: this.hue,
                s: S,
                l: L
            }
        }
        return [this.hue, S, L];

    }

    toHSL(){
        const [H, S, L] = this.toHSLValues();
        return `hsl(${H},${S * 100},${L * 100})`;
    }

}


function _cm_get_color(color){
    if(color instanceof RGBColor){
        return color;
    }
    else{
        return new RGBColor(color);
    }
}


export function colorMerge(c_from, c_to, coef, c_through){
    let color1, color2;
    if(c_through){
        if(coef < 0.5){
            color1 = _cm_get_color(c_to);
            color2 = _cm_get_color(c_through);
            coef = coef / 0.5;
        }
        else if(coef > 0.5){
            color1 = _cm_get_color(c_through);    
            color2 = _cm_get_color(c_from);
            coef = (coef - 0.5) / 0.5;
        }
        else if(coef == 0.5){
            return c_through;
        }
    }
    else{
        color1 = _cm_get_color(c_from);
        color2 = _cm_get_color(c_to);
    }
    const res = [];
    const spectra = ["r", "g", "b"];
    for(let spectrum of spectra){
        const s1 = color1[spectrum];
        const s2 = color2[spectrum];
        res.push(parseInt(s1 - (s1 - s2) * coef));
    }
    return `rgb(${res[0]},${res[1]},${res[2]})`;
}


class Intervals{

    constructor(){
        this.intervals = [];
        this.size = 0;
    }
    
    add(interval){
        interval.sort((a, b)=>a-b);
        const size = interval[1] - interval[0];
        this.size += size;
        this.intervals.push({
            from : interval[0],
            to : interval[1],
            size : size,
        });
    }
    
    slice(parts){
        const p = this.size / parts;
        const res = [];
        for(let i=1; i<parts; i++){
            let val = p * i;
            let c = 0;
            let rest = val;
            for(let interval of this.intervals){
                c += interval.size;
                if(val <= c){
                    res.push(interval.from + rest);
                    break;
                }
                else{
                    rest -= interval.size;
                }
            }
        }
        return res;
    }
}

export function getColors(count){
    const baseColors = ["#D91D28", "#0075BC", "#6da900", "#FFB5A0", "#D6F4FF", "#C7F170"];

    let intervalSplits = 0;
    while(count > (baseColors.length + (intervalSplits ? (baseColors.length * 2**intervalSplits) : 0 ))){
        intervalSplits++;
    }

    const bcs = [];
    for(const baseColor of baseColors){
        bcs.push(new RGBColor(baseColor));
    }
    const res = [...baseColors];
    if(intervalSplits >= 1){
        const derColors = [];
        for(const color of bcs){
            const hsvColor = color.toHSVValues()
            const svIdxs = [1, 2];
            const svIntervals = [];
            for(const svIdx of svIdxs){
                const val = hsvColor[svIdx];
                const ivl = new Intervals();
                if(val >= 0.4){
                    ivl.add([0.2, val - 0.1]);
                }
                if(val <= 0.8){
                    ivl.add([val + 0.1, 1]);
                }
                svIntervals.push(ivl.slice(intervalSplits + 1));
            }
            const ss = [null, ...svIntervals[0]];
            const vs = [null, ...svIntervals[1]];
            const clrs = []
            for(let sVal of ss){
                if(sVal === null){
                    sVal = hsvColor[1];
                }
                for(let vVal of vs){
                    if(vVal === null){
                        vVal = hsvColor[2];
                    }
                    if(sVal == hsvColor[1] && vVal == hsvColor[2]){
                        continue;
                    }
                    const new_color = new RGBColor(`hsv(${hsvColor[0]},${parseInt(sVal * 100)},${parseInt(vVal * 100)})`);
                    clrs.push(new_color);
                }    
            }
            derColors.push(clrs);
            // for(var s_val=0; s_val < interval_splits; s_val++){
            //     for(var v_val=0; v_val < interval_splits; v_val++){
            //         if(s_val == 0 && v_val == 0){
            //             continue;
            //         }
                    
            //     }    
            // }
        }
        const dcl = derColors[0].length;
        for(let i=0; i<dcl; i++){
            for(let j=0; j<derColors.length; j++){
                res.push(derColors[j][i].toHex());
                if(res.length == count){
                    return res;
                }
            }
        }

    }
    return res;

}


// https://stackoverflow.com/questions/9733288/how-to-programmatically-calculate-the-contrast-ratio-between-two-colors
const RED = 0.2126;
const GREEN = 0.7152;
const BLUE = 0.0722;

const GAMMA = 2.4;

export function luminance(color){
    const {r, g, b} = new RGBColor(color)
    const a = [r, g, b].map((v) => {
        v /= 255;
        return v <= 0.03928
            ? v / 12.92
            : Math.pow((v + 0.055) / 1.055, GAMMA);
        });
    return a[0] * RED + a[1] * GREEN + a[2] * BLUE;
}


export function contrast(c1, c2){
    const lum1 = luminance(c1);
    const lum2 = luminance(c2);
    const brightest = Math.max(lum1, lum2);
    const darkest = Math.min(lum1, lum2);
    return (brightest + 0.05) / (darkest + 0.05);
}


// function HSDiff(c1, c2, t){
//     const pc1 = new RGBColor(c1);
//     const pc2 = new RGBColor(c2);

//     if(!(pc1.ok && pc2.ok)){
//         console.warn(`Invalid color: ${c1}, ${c2}`);
//         return 0;
//     }
//     const hc1 = pc1[`toHS${t}Values`](true);
//     const hc2 = pc2[`toHS${t}Values`](true);
//     const diffs = [];
//     for(const c of ["s", t.toLowerCase()]){
//         diffs.push(Math.sqrt((hc1[c] - hc2[c])**2));
//     }

//     const hvals = [hc1.h, hc2.h];
//     hvals.sort((a, b)=>a-b);
//     const [h1, h2] = hvals;
//     const d1 = Math.sqrt((h1 - h2)**2);
//     const d2 = Math.sqrt((360 - h2 + h1)**2);
//     const hdiff = Math.min(d1, d2);
//     return [hdiff / 180, ...diffs];
//     // return 1 - average([hdiff / 180, ...diffs]);
// }


// export function HSVDiff(c1, c2){
//     return HSDiff(c1, c2, "V");
// }

// export function HSLDiff(c1, c2){
//     return HSDiff(c1, c2, "L");
// }

// export function RGBDiff(c1, c2){
//     const pc1 = new RGBColor(c1);
//     const pc2 = new RGBColor(c2);

//     if(!(pc1.ok && pc2.ok)){
//         console.warn(`Invalid color: ${c1}, ${c2}`);
//         return 0;
//     }
//     let diff = 0;
//     for(const ch of ["r", "g", "b"]){
//         diff += (Math.abs(pc1[ch] - pc2[ch]) / 255) * 1 / 3;
//     }

//     return diff;
// }

