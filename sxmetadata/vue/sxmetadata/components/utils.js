const uuid_re = /[a-z0-9]{8}(?:-[a-z0-9]{4}){3}-[a-z0-9]{12}/g;

export function extractUUIDs(text){
    const res = new Set();
    for(const [uuid] of text.matchAll(uuid_re)){
        res.add(uuid);
    }
    return res;
}
