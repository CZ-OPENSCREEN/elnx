<template>
    <screenx-template v-if="components">
        <template #page>
            <div class="flex flex-center">
                <component
                    :is="components.detail" v-bind="$attrs"
                    :object="objectLoc" :cfg="cfg"
                    @refresh-object="refreshObject"
                    @edit="edit"
                >
                    <template #actions>
                        <div class="flex justify-end">
                            <component
                                :is="components.actions" :object="objectLoc" :cfg="cfg" type="detail" class="q-mr-xs"
                                no-expand force-redirect @tag-edit="editTags=true" @refresh-object="refreshObject"
                            />
                            <component :is="components.export" :cfg="cfg" :ids="[objectLoc.pk]" :object="objectLoc"></component>
                        </div>
                    </template>
                </component>
                <tag-edit-dialog
                    @hide="editTags=false" :model="cfg.model" :pk="objectLoc.pk" :model-value="editTags" @update:tags="refreshObject"
                />
            </div>
        </template>
    </screenx-template>
</template>

<script>
    import {ref, toRefs, shallowRef} from "vue";

    import {getInstance as getBrowse} from "../config/browse.js";
    import BrowseExport from "../components/BrowseExport.vue";
    import TagEditDialog from "../components/TagEditDialog.vue";
    import initData from "../initData.js";

    export default {
        components: {
            // ScreenxTemplate,
            BrowseExport,
            TagEditDialog,
        },
        props: ["object", "cfg"],
        setup(props){
            const {object, cfg} = toRefs(props);
            const objectLoc = ref(object.value);
            const editTags = ref(false);

            async function refreshObject(){
                const id = await initData();
                objectLoc.value = id.object;
            }

            const components = shallowRef(null);
            getBrowse(cfg.value).then(bcfg=>{
                components.value = {
                    detail: bcfg.getComponent("detail"),
                    actions: bcfg.getComponent("objectActions"),
                    export: bcfg.getComponent("export"),
                };
            });

            function edit(){
                window.location = cfg.value.urls.edit.replace('0000', object.value[cfg.value.table.idCol.field]);
            }

            return {objectLoc, editTags, refreshObject, edit, components};
        }
    };
</script>
