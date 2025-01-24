<template>
    <screenx-template>
        <template #page>
            <div class="flex flex-center">
                <component
                    :is="detailComponent" v-bind="$attrs"
                    :object="objectLoc" :cfg="cfg"
                    @refresh-object="refreshObject"
                    @edit="edit"
                >
                    <template #actions>
                        <div class="flex justify-end">
                            <component
                                :is="actionsComponent" :object="objectLoc" :cfg="cfg" type="detail" class="q-mr-xs"
                                no-expand force-redirect @tag-edit="editTags=true" @refresh-object="refreshObject"
                            />
                            <component :is="exportComponent" :cfg="cfg" :ids="[objectLoc.pk]" :object="objectLoc"></component>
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
    import {ref, toRefs} from "vue";

    import {getInstance as getBrowse} from "@screenx/core/config/browse";
    // import ScreenxTemplate from "/src/ScreenxTemplate";
    import BrowseExport from "@screenx/core/components/BrowseExport";
    import TagEditDialog from "@screenx/core/components/TagEditDialog";
    import initData from "@screenx/core/initData";
    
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

            const bcfg = getBrowse(cfg.value);
            const detailComponent = bcfg.getComponent("detail");
            const actionsComponent = bcfg.getComponent("objectActions");
            const exportComponent = bcfg.getComponent("export");

            function edit(){
                window.location = cfg.value.urls.edit.replace('0000', object.value[cfg.value.table.idCol.field]);
            }

            return {objectLoc, editTags, refreshObject, detailComponent, actionsComponent, exportComponent, edit};
        }
    };    
</script>