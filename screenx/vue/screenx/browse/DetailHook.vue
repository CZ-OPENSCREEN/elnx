 <template>
     <div class="sx-object-section" v-for="(a, idx) in attrs" v-show="!a.hideEmpty || a.count">
        <div class="sx-object-title" v-if="a.label">
            <div class="left items-start">
                <q-icon :name="a.icon" v-if="a.icon"></q-icon>
                <div>{{a.label}}</div>
            </div>
            <div v-if="a.count !== false" class="sx-count">{{a.count || 0}}</div>
        </div>
        <component v-bind="{...ca, ...$attrs}" :enrich="enrich" @enrich="onEnrich" :is="components[idx]" @update:count="a.count=$event" />
    </div>
 </template>

<script>
    import {toRefs, watch, computed} from "vue";
    export default {
        props: ["components", "attributes", "onEnrich", "enrich"],
        inheritAttrs: false,
        setup(props){
            const {components, attributes, enrich} = toRefs(props);
            const ca = computed(function(){
                return {...enrich.value}
            })
            return {
                attrs: attributes, ca // unpack ref
            }
        }

    }
</script>