<template>
    <div class="flex items-center no-wrap grid-gap-025">
        <q-btn :key="idx" v-for="(btn, idx) in buttons" dense stretch class="q-px-sm q-py-xs lh-1" style="border-radius: 3px !important" v-bind="{...btnCfg, ...btn.cfg}" :icon="btn.icon">
            <q-tooltip>{{btn.label}}</q-tooltip>
        </q-btn>
        <q-btn v-if="menuItems.length" icon="fa fa-bars" dense color="primary" class="fs-07 q-pa-sm lh-1">
            <q-menu>
                <q-list>
                    <q-item :key="idx" v-for="(mi, idx) in menuItems" clickable v-bind="mi.cfg">
                        <q-item-section avatar>
                            <q-icon :name="mi.icon"></q-icon>
                        </q-item-section>
                        <q-item-section>{{mi.label}}</q-item-section>
                    </q-item>
                    <slot name="menu"></slot>
                </q-list>
            </q-menu>
        </q-btn>

        <slot name="buttons" :btnCfg="{...btnCfg}"></slot>
    </div>
</template>

<script>
    import {computed, toRefs, ref} from "vue";
    import {hasKey} from "@screenx/core/utils.js";

export default {
    props: {
        cfg: Object,
        object: Object,
        type: {
            type: String,
            default: "tile",
        },
        noExpand: {
            type: Boolean,
            default: false,
        },
        extraActions: Array,
        menu: {
            type: Boolean,
            default: false,
        },
        menuExempt: {
            type: Array,
            default(){
                return ["expand"];
            },
        },
        forceRedirect: { // always redirect to edit page(s) e.g. in case of standalone detail page
            type: Boolean,
            defaul: false,
        }
    },
    emits: ["edit", "detail", "tagEdit"],
    setup(props, {emit}){
        const {cfg, object, type, noExpand, extraActions, menu, menuExempt, forceRedirect} = toRefs(props);
        const btnCfg = computed(function(){
            switch(type.value){
                case "table":
                    return {
                        size: "sm",
                        color: "primary",
                        dense: true,
                        flat: false,
                    };
                case "tile":
                    return {
                        class: "sx-object-button",
                        flat: false,
                        dense: true,
                    }
                case "detail":
                    // nada
                    break;
            }

            return {
                color: "primary",
            }
        });

        const editFilter = function(){
                const res = cfg.value.editObject && cfg.value.permissions.change;
                if(res){
                    if(hasKey(object.value, "user_can_edit")){
                        return object.value.user_can_edit;
                    }
                }
                return res;
        }

        const editBtn = {
            name: "edit",
            label: "Edit",
            icon: "fa fa-edit",
            filter: editFilter,
        };
        const editBtnCfg = {};
        if(cfg.value.addRedirect || forceRedirect.value){
            editBtnCfg.type = "a";
            editBtnCfg.href = cfg.value.urls.edit.replace('0000', object.value[cfg.value.table.idCol.field]);
        }
        else{
            editBtnCfg.onClick = ()=>{
                emit("edit", object.value.pk);
            }
        }
        editBtn.cfg = editBtnCfg;

        const defaultActions = ref([
            {
                name: "expand",
                label: "View detail",
                icon: "fa fa-expand-alt",
                cfg: {
                    onClick(){
                        emit('detail');
                    }
                },
                filter(){
                    return cfg.value.expandObject && !noExpand.value;
                }
            },
            {
                name: "tags",
                label: "Edit tags",
                icon: `fa${type.value == 'table' ? 'r' : 's'} fa-tag`,
                cfg: {
                    onClick(){
                        emit('tagEdit');
                    }
                },
                filter: editFilter,
            },
            editBtn,
        ]);

        const mes = computed(function(){
            return new Set(menuExempt.value);
        });

        const buttons = computed(function(){
            const res = [];
            for(const act of [...(extraActions.value || []), ...defaultActions.value]){
                if(menu.value && !mes.value.has(act.name)){
                    continue;
                }
                if(!act.filter || act.filter()){
                    res.push(act);
                }
            }
            return res;

        });

        const menuItems = computed(function(){
            const res = [];
            if(menu.value){
                for(const act of [...(extraActions.value || []), ...defaultActions.value]){
                    if(mes.value.has(act.name) || (act.filter && !act.filter())){
                        continue;
                    }
                    res.push(act)
                }
            }
            return res;
        });

        return {
            buttons, btnCfg, menuItems
        }
    },
}
</script>