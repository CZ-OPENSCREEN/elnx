import axios from "axios";
import {Cookies} from "quasar";

import {urls} from "/src/screenx/utils";

export function tags(object, model){
    async function updateTags(tags){
        await axios.put(await urls("tags"), {
            pk: object.value.pk,
            model: model.value,
            tags,
        }, {
            headers: {
                "X-CSRFToken": Cookies.get("csrftoken"),
            }
        });
        object.value.tags = tags;
    }

    return {updateTags};
}