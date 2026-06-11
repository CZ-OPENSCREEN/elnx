<template>
    <!-- <q-list>
        <slot name="list-start"></slot>
        <q-item :key="a.pk" v-for="a in attachments" clickable tag="a" :href="a.url" class="items-center">
            <q-icon :name="fileIcon(a)" size="sm" color="sx-dark-blue" class="q-mr-sm"></q-icon>
            <q-item-section>{{a.type || a.filename}}</q-item-section>
        </q-item>
    </q-list> -->
    <div class="flex items-center grid-gap-025">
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
    import {hasKey} from "@screenx/core/utils.js";

    const ext2icon = {
        "jpg": "image",
        "jpeg": "image",
        "png": "image",
        "bmp": "image",
        "tiff": "image",
        "pdf": "pdf",
        "xls": "excel",
        "xlsx": "excel",
        "csv": "excel",
    }

    export default {
        props: ["attachments"],
        methods: {
            fileIcon(a){
                const fn = a.filename;
                const fsplit = fn.split(".");
                const ext = fsplit[fsplit.length - 1].toLowerCase();
                if(hasKey(ext2icon, ext)){
                    return `far fa-file-${ext2icon[ext]}`;
                }
                return "far fa-file";
            },
        }
    }
</script>