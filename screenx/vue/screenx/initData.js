import axios from "axios";

export default async function(url=""){
    /*
        Facilitates retrieving initial data for root Vue components (Apps)
        Just re-calls current URL with single 'Accept' header to get JSON data
    */
    return (await axios(url, {
        headers: {
            'Accept': "application/json"
        }
    })).data;
}
