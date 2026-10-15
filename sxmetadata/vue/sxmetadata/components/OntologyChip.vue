<template>
	<!-- <q-chip class="q-ma-none q-px-sm">
		<a target="_blank" :href="href(data)" class="lh-1 flex items-center grid-gap-05 text-sx-dark-black no-wrap" v-if="data.value">
			<q-icon name="sym_o_account_tree"></q-icon>
			<span>{{data.label}}</span>
			<q-tooltip anchor="top middle">Go to ontology</q-tooltip>
		</a>
		<template v-else>{{data.label}}</template>
		<q-tooltip v-if="data.label.length >= 20">{{data.label}}</q-tooltip>
	</q-chip> -->

	<div>
		<a target="_blank" :href="href(data)" v-if="data.value">
			<q-icon name="sym_o_account_tree" class="q-mr-xs bg-sx-dark-green q-pa-xs shadow-1 text-white" style="border-radius: 50%"></q-icon>
			<q-tooltip anchor="top middle">Go to ontology</q-tooltip>
		</a>
		<span style="word-break: break-word;">{{data.label}}</span>
		
		<!-- <q-tooltip v-if="data.label.length >= 20">{{data.label}}</q-tooltip> -->
	</div>
</template>

<style scoped>
	a{
		text-decoration: none;
	}
</style>

<script>
	import {serviceTermHref} from "@screenx/ontology/components/composables.js";

	export default {
		props: ["data"],
		setup(props){
			return {
				href: serviceTermHref
			}
		}
	}
</script>
