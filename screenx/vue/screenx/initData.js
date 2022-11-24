import axios from "axios";

export default async function(url="", params=null){
    /*
        Facilitates retrieving initial data for root Vue components (Apps)
        Just re-calls current URL with single 'Accept' header to get JSON data
    */
    return (await axios.get(url, {
        headers: {
            'Accept': "application/json"
        },
        params: params ? params : {}
    })).data;
}
