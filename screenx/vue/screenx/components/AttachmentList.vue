<template>
    <div class="flex items-center grid-gap-025">
        <slot name="list-start"></slot>
        <q-btn size="sm"
            :key="a.pk"
            v-for="a in attachments"
            clickable
            class="q-pl-xs"
            type="link"
            tag="a"
            :href="a.url"
            :icon="fileIcon(a)"
            :label="a.type || a.filename"
            color="primary"
        >
        </q-btn>
    </div>
</template>

<script>
    import {hasKey} from "../utils.js";

    const ext2icon = {
        "jpg": "sym_o_image",
        "jpeg": "sym_o_image",
        "png": "sym_o_image",
        "bmp": "sym_o_image",
        "tiff": "sym_o_image",
        "pdf": "sym_o_picture_as_pdf",
        "xls": "sym_o_table_view",
        "xlsx": "sym_o_table_view",
        "csv": "sym_o_table_view",
    }

    export default {
        props: ["attachments"],
        methods: {
            fileIcon(a){
                const fn = a.filename;
                const fsplit = fn.split(".");
                const ext = fsplit[fsplit.length - 1].toLowerCase();
                if(hasKey(ext2icon, ext)){
                    return ext2icon[ext];
                }
                return "sym_o_description";
            },
        }
    }
</script>
