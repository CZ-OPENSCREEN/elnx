<template>
    <div>
        <slot :btnCfg="{...btnCfg}"></slot>
        <q-btn v-if="cfg.tags" :icon="`fa${type == 'table' ? 'r' : 's'} fa-tag`" v-bind="btnCfg" @click="$emit('tagEdit', object.pk)">
            <q-tooltip>Edit tags</q-tooltip>
        </q-btn>
        <q-btn v-if="cfg.editObject && cfg.permissions.change" v-bind="editCfg" icon="fa fa-edit">
            <q-tooltip>Edit</q-tooltip>
        </q-btn>
        <q-btn v-if="cfg.expandObject && !noExpand" v-bind="btnCfg" icon="fa fa-expand-alt" @click="$emit('detail', object.pk)">
            <q-tooltip>View detail</q-tooltip>
        </q-btn>
    </div>
</template>

<script>
export default {
    props: {
        cfg: Object,
        object: Object,
        type: {
            type: String,
            default: "tile",
        },
        forceRedirect: {
            type: Boolean,
            defaul: false,
        },
        noExpand: {
            type: Boolean,
            default: false,
        }
    },
    emits: ["edit", "detail", "tagEdit"],
    computed: {
        btnCfg(){
            switch(this.type){
                case "table":
                    return {
                        size: "sm",
                        color: "primary",
                        dense: true,
                        flat: true,
                    };
                case "tile":
                    return {
                        class: "sx-object-button",
                        flat: true,
                        dense: true,
                    }
            }
            return {
                color: "primary",
            }
        },
        editCfg(){
            const ret = {...this.btnCfg};
            if(this.cfg.addRedirect || this.forceRedirect){
                ret.type = "a";
                ret.href = this.cfg.urls.edit.replace('0000', this.object[this.cfg.tableIdCol.field]);
            }
            else{
                ret.onClick = ()=>{
                    this.$emit("edit", this.object.pk);
                }
            }
            return ret;
        }
    }
}
</script>