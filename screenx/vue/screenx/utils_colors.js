import {hasKey} from "./utils";


/**
 * A class to parse color values
 * @author Stoyan Stefanov <sstoo@gmail.com>
 * @link   http://www.phpied.com/rgb-color-parser-in-javascript/
 * @license Use it if you like it
 */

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
        const simple_colors = { aliceblue: 'f0f8ff', antiquewhite: 'faebd7', aqua: '00ffff', aquamarine: '7fffd4', azure: 'f0ffff', beige: 'f5f5dc', bisque: 'ffe4c4', black: '000000', blanchedalmond: 'ffebcd', blue: '0000ff', blueviolet: '8a2be2', brown: 'a52a2a', burlywood: 'deb887', cadetblue: '5f9ea0', chartreuse: '7fff00', chocolate: 'd2691e', coral: 'ff7f50', cornflowerblue: '6495ed', cornsilk: 'fff8dc', crimson: 'dc143c', cyan: '00ffff', darkblue: '00008b', darkcyan: '008b8b', darkgoldenrod: 'b8860b', darkgray: 'a9a9a9', darkgreen: '006400', darkkhaki: 'bdb76b', darkmagenta: '8b008b', darkolivegreen: '556b2f', darkorange: 'ff8c00', darkorchid: '9932cc', darkred: '8b0000', darksalmon: 'e9967a', darkseagreen: '8fbc8f', darkslateblue: '483d8b', darkslategray: '2f4f4f', darkturquoise: '00ced1', darkviolet: '9400d3', deeppink: 'ff1493', deepskyblue: '00bfff', dimgray: '696969', dodgerblue: '1e90ff', feldspar: 'd19275', firebrick: 'b22222', floralwhite: 'fffaf0', forestgreen: '228b22', fuchsia: 'ff00ff', gainsboro: 'dcdcdc', ghostwhite: 'f8f8ff', gold: 'ffd700', goldenrod: 'daa520', gray: '808080', green: '008000', greenyellow: 'adff2f', honeydew: 'f0fff0', hotpink: 'ff69b4', indianred : 'cd5c5c', indigo : '4b0082', ivory: 'fffff0', khaki: 'f0e68c', lavender: 'e6e6fa', lavenderblush: 'fff0f5', lawngreen: '7cfc00', lemonchiffon: 'fffacd', lightblue: 'add8e6', lightcoral: 'f08080', lightcyan: 'e0ffff', lightgoldenrodyellow: 'fafad2', lightgrey: 'd3d3d3', lightgreen: '90ee90', lightpink: 'ffb6c1', lightsalmon: 'ffa07a', lightseagreen: '20b2aa', lightskyblue: '87cefa', lightslateblue: '8470ff', lightslategray: '778899', lightsteelblue: 'b0c4de', lightyellow: 'ffffe0', lime: '00ff00', limegreen: '32cd32', linen: 'faf0e6', magenta: 'ff00ff', maroon: '800000', mediumaquamarine: '66cdaa', mediumblue: '0000cd', mediumorchid: 'ba55d3', mediumpurple: '9370d8', mediumseagreen: '3cb371', mediumslateblue: '7b68ee', mediumspringgreen: '00fa9a', mediumturquoise: '48d1cc', mediumvioletred: 'c71585', midnightblue: '191970', mintcream: 'f5fffa', mistyrose: 'ffe4e1', moccasin: 'ffe4b5', navajowhite: 'ffdead', navy: '000080', oldlace: 'fdf5e6', olive: '808000', olivedrab: '6b8e23', orange: 'ffa500', orangered: 'ff4500', orchid: 'da70d6', palegoldenrod: 'eee8aa', palegreen: '98fb98', paleturquoise: 'afeeee', palevioletred: 'd87093', papayawhip: 'ffefd5', peachpuff: 'ffdab9', peru: 'cd853f', pink: 'ffc0cb', plum: 'dda0dd', powderblue: 'b0e0e6', purple: '800080', red: 'ff0000', rosybrown: 'bc8f8f', royalblue: '4169e1', saddlebrown: '8b4513', salmon: 'fa8072', sandybrown: 'f4a460', seagreen: '2e8b57', seashell: 'fff5ee', sienna: 'a0522d', silver: 'c0c0c0', skyblue: '87ceeb', slateblue: '6a5acd', slategray: '708090', snow: 'fffafa', springgreen: '00ff7f', steelblue: '4682b4', tan: 'd2b48c', teal: '008080', thistle: 'd8bfd8', tomato: 'ff6347', turquoise: '40e0d0', violet: 'ee82ee', violetred: 'd02090', wheat: 'f5deb3', white: 'ffffff', whitesmoke: 'f5f5f5', yellow: 'ffff00', yellowgreen: '9acd32'};
        
        if(hasKey(simple_colors, color_string)){
            color_string = simple_colors[color_string];
        }

        // end of simple type-in colors

        // array of color definition objects
        const d = String.raw`\d{1,3}`, s = String.raw`[0-9\.]+`, f = String.raw`\d{1,3}(?:\.\d+)?`;
        const color_defs = [
            {
                re: RegExp(String.raw`^rgb\s*\(\s*(${d})\s*,\s*(${d})\s*,\s*(${d})\s*\)$`),
                example: ['rgb(123, 234, 45)', 'rgb(255,234,245)'],
                process: function (bits){
                    return [
                        parseInt(bits[1]),
                        parseInt(bits[2]),
                        parseInt(bits[3]),
                        1
                    ];
                }
            },
            {
                re: RegExp(String.raw`^rgba\s*\(\s*(${d})\s*,\s*(${d})\s*,\s*(${d})\s*,\s*(${s})\s*\)$`),
                example: ['rgba(123, 234, 45, 0.8)', 'rgb(255,234,245, .2)'],
                process: function (bits){
                    var a = parseFloat(bits[4]);
                    if(isNaN(a) || a > 1 || a < 0){
                        return false;
                    }
                    return [
                        parseInt(bits[1]),
                        parseInt(bits[2]),
                        parseInt(bits[3]),
                        a,
                    ];
                }
            },
            {
                re: RegExp(String.raw`^hsv\(\s*(${f})\s*,\s*(${f})\s*,\s*(${f})\s*\)$`),
                example: ['hsv(95, 80.8, 91.8)', 'hsv(329,8.2,100)'],
                process: function (bits){
                    let H = parseFloat(bits[1]), S = parseFloat(bits[2])/100, V = parseFloat(bits[3])/100;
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
                process: function (bits){
                    return [
                        parseInt(bits[1], 16),
                        parseInt(bits[2], 16),
                        parseInt(bits[3], 16),
                        1,
                    ];
                }
            },
            {
                re: /^(\w{1})(\w{1})(\w{1})$/,
                example: ['#fb0', 'f0f'],
                process: function (bits){
                    return [
                        parseInt(bits[1] + bits[1], 16),
                        parseInt(bits[2] + bits[2], 16),
                        parseInt(bits[3] + bits[3], 16),
                        1,
                    ];
                }
            }
        ];

        // search through the definitions to find a match
        // for (let i = 0; i < color_defs.length; i++) {
        for(const cd of color_defs){
            const re = cd.re;
            const processor = cd.process;
            const bits = re.exec(color_string);
            if(bits){
                const channels = processor(bits);
                this.r = channels[0];
                this.g = channels[1];
                this.b = channels[2];
                this.a = channels[3]
                this.ok = true;
            }

        }

        // validate/cleanup values
        this.r = (this.r < 0 || isNaN(this.r)) ? 0 : ((this.r > 255) ? 255 : this.r);
        this.g = (this.g < 0 || isNaN(this.g)) ? 0 : ((this.g > 255) ? 255 : this.g);
        this.b = (this.b < 0 || isNaN(this.b)) ? 0 : ((this.b > 255) ? 255 : this.b);
    }

    // some getters
    toRGB(){
        return `rgb(${this.r},${this.g},${this.b})`;
    }
    
    toRGBA(){
        return `rgba(${this.r},${this.g},${this.b},${this.a})`;
    }

    toHex(){
        let r = this.r.toString(16);
        let g = this.g.toString(16);
        let b = this.b.toString(16);
        if (r.length == 1) r = `0${r}`;
        if (g.length == 1) g = `0${g}`;
        if (b.length == 1) b = `0${b}`;
        return `#${r}${g}${b}`;
    }
    
    toHSVValues(){

        let rd = this.r / 255;
        let gd = this.g / 255;
        let bd = this.b / 255;

        let max = Math.max(rd, gd, bd);
        let min = Math.min(rd, gd, bd);

        let H;
        if(max == min){
            H = 0;
        }
        else if(max == rd && gd >= bd){
            H = 60 * ((gd-bd)/(max-min));
        }
        else if(max == rd && gd < bd){
            H = 60 * ((gd-bd)/(max-min)) + 360;
        }
        else if(max == gd){
            H = 60 * ((bd-rd)/(max-min)) + 120;
        }
        else if(max == bd){
            H = 60 * ((rd-gd)/(max-min)) + 240;
        }

        let S;
        if(max == 0){
            S = 0;
        }
        else{
            S = 1-(min/max);
        }

        let V = max;
        return [H, S, V];
    }

    toHSV(){
        var hsv = this.toHSVValues();
        return `hsv(${hsv[0]},${hsv[1]*100},${hsv[2]*100})`;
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