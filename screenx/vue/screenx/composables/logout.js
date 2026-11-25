import axios from "axios";
import {Cookies, Notify} from "quasar";

import {urls} from "../utils.js";

export async function screenxLogout(){
    try {
        const url = await urls("logout")
        await axios.post(url, null, {
            headers: {"X-CSRFToken": Cookies.get("csrftoken")},
        })
        window.location.reload()
    }
    catch (err) {
        console.warn(err)
        Notify.create({message: `Logout failed, please try again or report the issue: ${err}`,
                       type: "negative"})
    }
}
