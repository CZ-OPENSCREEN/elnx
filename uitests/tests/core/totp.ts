// https://github.com/turistu/totp-in-javascript/blob/main/totp.js
export async function totp(key: string, secs = 30, digits = 6){
    return hotp(unbase32(key), pack64bu(Date.now() / 1000 / secs), digits);
}
async function hotp(key: BufferSource, counter: BufferSource, digits: number){
    const crypto = globalThis.crypto.subtle;
    if(!crypto) throw Error('no globalThis.crypto.subtle object available');
    const k = await crypto.importKey('raw', key, {name: 'HMAC', hash: 'SHA-1'}, false, ['sign']);
    return hotp_truncate(await crypto.sign('HMAC', k, counter), digits);
}
function hotp_truncate(buf: ArrayBuffer, digits: number){
    const a = new Uint8Array(buf), i = a[19] & 0xf;
    return fmt(10, digits, ((a[i]&0x7f)<<24 | a[i+1]<<16 | a[i+2]<<8 | a[i+3]) % 10**digits);
}

function fmt(base: number, width: number, num: number){
    return num.toString(base).padStart(width, '0')
}
function unbase32(s: string){
    const binary = (s.toLowerCase().match(/\S/g)||[]).map((c: string) => {
        const i = 'abcdefghijklmnopqrstuvwxyz234567'.indexOf(c);
        if(i < 0) throw Error(`bad char '${c}' in key`);
        return fmt(2, 5, i);
    }).join('');
    if(binary.length < 8) throw Error('key too short');
    return new Uint8Array(binary.match(/.{8}/g)!.map(d => parseInt(d, 2)));
}
function pack64bu(v: number){
    const b = new ArrayBuffer(8), d = new DataView(b);
    d.setUint32(0, v / 2**32);
    d.setUint32(4, v);
    return b;
}

