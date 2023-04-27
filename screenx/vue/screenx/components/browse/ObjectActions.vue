<template>
    <div>
        <slot :btnCfg="{...btnCfg}"></slot>

       <!--  <q-btn v-if="cfg.tags" :icon="`fa${type == 'table' ? 'r' : 's'} fa-tag`" v-bind="btnCfg" @click="$emit('tagEdit', object.pk)">
            <q-tooltip>Edit tags</q-tooltip>
        </q-btn>
        <q-btn v-if="cfg.editObject && cfg.permissions.change" v-bind="editCfg" icon="fa fa-edit">
            <q-tooltip>Edit</q-tooltip>
        </q-btn>
        <q-btn v-if="cfg.expandObject && !noExpand" v-bind="btnCfg" icon="fa fa-expand-alt" @click="$emit('detail', object.pk)">
            <q-tooltip>View detail</q-tooltip>
        </q-btn> -->

        <q-btn v-for="btn in buttons" v-bind="{...btn.btnCfg, ...btn.cfg}" :icon="btn.icon">
            <q-tooltip>{{btn.label}}</q-tooltip>
        </q-btn>
    </div>
</template>

<script>
    import {computed, toRefs, ref} from "vue";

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
        },
        addButtons: Array,
    },
    emits: ["edit", "detail", "tagEdit"],
    setup(props, {emit}){
        const {cfg, object, type, forceRedirect, noExpand, addButtons} = toRefs(props);
        const btnCfg = computed(function(){
            switch(type.value){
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
        });
        const editCfg = computed(function(){
            // const ret = {...btnCfg.value};
            if(cfg.value.addRedirect || forceRedirect.value){
                ret.type = "a";
                ret.href = cfg.value.urls.edit.replace('0000', object.value[cfg.value.tableIdCol.field]);
            }
            else{
                ret.onClick = ()=>{
                    this.$emit("edit", this.object.pk);
                }
            }
            return ret;
        });

        const editBtn = {
            name: "edit",
            label: "Edit",
            icon: "fa fa-edit",
            btnCfg: btnCfg.value,
            filter(){
                return cfg.value.editObject && cfg.value.permissions.change;
            }
        };
        const editBtnCfg = {};
        if(cfg.value.addRedirect || forceRedirect.value){
                editBtnCfg.type = "a";
                editBtnCfg.href = cfg.value.urls.edit.replace('0000', object.value[cfg.value.tableIdCol.field]);
        }
        else{
            editBtnCfg.onClick = ()=>{
                emit("edit", object.value.pk);
            }
        }
        editBtn.cfg = editBtnCfg;

        const defaultButtons = ref([
            {
                name: "tags",
                label: "Edit tags",
                icon: `fa${type.value == 'table' ? 'r' : 's'} fa-tag`,
                btnCfg: btnCfg.value,
                cfg: {
                    onClick(){
                        emit('tagEdit', object.value.pk);
                    }
                },
                filter(){
                    return cfg.value.tags;
                },
            },
            editBtn,
            {
                name: "expand",
                label: "View detail",
                icon: "fa fa-expand-alt",
                btnCfg: btnCfg.value,
                cfg: {
                    onClick(){
                        emit('detail', object.pk);
                    }
                },
                filter(){
                    return cfg.value.expandObject && !noExpand.value;
                }
            },
        ]);

        const buttons = computed(function(){
            const res = [];
            for(const db of [...defaultButtons.value, ...(addButtons.value || [])]){
                if(!db.filter || db.filter()){
                    res.push(db);
                }
            }
            return res;

        });

        return {
            buttons, btnCfg
        }
    },
}
</script>