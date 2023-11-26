<template>
    <div class="sx-container q-pa-lg">
        <div class="sx-top">
            <div class="sx-title">
                {{object._label}}
            </div>
            <div>
                <slot name="action"></slot>
            </div>
        </div>
        
        <q-card class="q-pb-sm">
            <div class="sx-table">
                <template v-for="(field, index) in cfg.fields" :key="index">
                    <div class="sx-row" v-if="field.label">
                        <div class="sx-label">
                            {{ field.label }}
                        </div>
                        <div class="sx-value">
                            <div>
                                {{object[index]}}
                            </div>
                        </div>
                    </div>
                </template>
                <div class="sx-row" v-if="object.attachments && object.attachments.length">
                    <div class="sx-label">Attachments</div>
                    <div class="sx-value">
                        <attachment-list :attachments="object.attachments"></attachment-list>
                    </div>
                </div>
            </div>
        </q-card>
    </div>
</template>


<style scoped type="text/css">
	
</style>

<script type="text/javascript">
import AttachmentList from "@screenx/core/components/AttachmentList";

export default {

    props: ["object", "cfg"],
    //emits: ["update:initialObject", "attached"],
    components: {
        AttachmentList,
    },

    // setup(props) {
    //     const object = reactive(props.initialObject);

    //     return {
    //         object,
    //     }
    // },
}
</script>
