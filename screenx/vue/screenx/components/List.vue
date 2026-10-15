<template>
    <span v-if="inline" class="sx-list sx-inline-list">
        <q-icon v-if="separatorBefore" name="sym_o_circle" class="q-mr-sm text-sx-gray" />
        
        <template v-if="!links">
            <template v-for="(l, i) in list" :key="l">
                <span class="q-mr-sm">{{ l }}</span>
                <q-icon v-if="i < list.length-1" name="sym_o_circle" class="q-mr-sm text-sx-light-black" />
            </template>
        </template>
        
        <template v-else>
            <template v-for="(l, i) in list" :key="l[0]">
                <a :href="l[1]" :target="externalLinks ? '_blank' : ''" class="q-mr-sm">{{ l[0] }}
                    <q-icon name="sym_o_open_in_new" />
                </a>
                <q-icon v-if="i < list.length-1" name="sym_o_circle" class="q-mr-sm text-sx-light-black" />
            </template>
        </template>

    </span>

    <div v-else class="sx-list">
        
        <template v-if="!links">
            <div class="flex items-baseline no-wrap" v-for="l in list" :key="l">
                <q-icon v-if="list.length > 1" name="sym_o_circle" class="q-mr-sm text-sx-dark-green" />
                <text-ellipsis :value="l" :maxLength="30"></text-ellipsis>
            </div>
        </template>
        
        <template v-else>
            <div class="flex items-baseline no-wrap" v-for="l in list" :key="l[0]">
                <q-icon name="sym_o_circle" class="q-mr-sm text-sx-light-black" />
                <a :href="l[1]" :target="externalLinks ? '_blank' : ''" class="q-mr-sm">{{ l[0] }}
                    <q-icon name="sym_o_open_in_new" />
                </a>
            </div>
        </template>
        
    </div>
</template>

<script>
    import TextEllipsis from "@screenx/core/components/TextEllipsis.vue";
    export default {
        components: {TextEllipsis},
        props: ["list", "inline", "links", "externalLinks", "separatorBefore"],
        methods: {}
    }
</script>

<style>
    .sx-list i{
        font-size: 0.5rem;
    }

    .sx-list{
        text-align: left;
    }
</style>