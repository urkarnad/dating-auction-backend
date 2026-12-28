export type Named = { id: number; name: string };
export type Role = Named & { needs_study_info: boolean };
export type Gender = { id: number; gender: string };
export type Year = { id: number; year: string | number };

export type LotPhoto = string | { id?: number; url: string };

export type LotComment = {
	id: number;
	text: string | null;
	created_at: string;
	parent: number | null;
	bid: number | null;
	bid_cancelled?: boolean;
	user_name: string | null;
	user_info?: string | null;
	user_lot?: number | null;
	user_id?: number | null;
	is_deleted?: boolean;
	user_avatar: string | null;
};

export type Pattern = 'none' | 'dots' | 'grid' | 'hearts';
export type CardStyle = 'solid' | 'glass' | 'outline';
export type BgFit = 'cover' | 'contain' | 'tile';

export type LotTheme = {
	bg_color?: string;
	accent?: string;
	text?: string;
	pattern?: Pattern;
	card_style?: CardStyle;
	bg_fit?: BgFit;
	bg_dim?: number;
	sticker?: string;
};

export type Lot = {
	id: number;
	user?: number;
	lot_number?: number;
	first_name: string;
	last_name: string;
	description: string | null;
	main_photo: string | null;
	photos?: LotPhoto[];
	last_bet: number | null;
	faculty?: string | null;
	major?: string | null;
	year?: string | number | null;
	role?: string | null;
	soundcloud_url?: string | null;
	instagram_url?: string | null;
	facebook_url?: string | null;
	comments?: LotComment[];
	theme?: LotTheme | null;
	background_image?: string | null;
	auction_ended?: boolean;
	// a bid reached the limit, so the lot is decided at the offline auction
	offline?: boolean;
	winner_name?: string | null;
	// only present for the winner
	payment?: { amount: number; code: string; url: string; is_paid: boolean } | null;
};

export type OfflineNotice =
	| {
			kind: 'invitation' | 'afterparty';
			text: string;
			lots: { id: number; amount: number; is_mine: boolean }[];
	  }
	| { kind: null };

export type Bid = {
	id: number;
	lot?: Lot | number;
	bet?: number;
	amount?: number;
	status?: string;
	created_at: string;
};

export type User = {
	id: number;
	first_name: string;
	last_name: string;
	// the API calls the avatar profile_pic; email is not part of the profile payload
	profile_pic?: string | null;
	discord_id?: string | null;
	email_notifications?: boolean;
	is_banned?: boolean;
	is_staff?: boolean;
	email?: string;
	description?: string | null;
};

export type Paginated<T> = {
	count: number;
	page_size?: number;
	results: T[];
};

export type ComplaintTheme = { id: number; name: string };

export type Complaint = {
	id: number;
	theme?: ComplaintTheme | string | null;
	lot?: number | null;
	lot_name?: string | null;
	text: string;
	created_at: string;
	status?: string;
};

export function photoUrl(photo: LotPhoto): string {
	return typeof photo === 'string' ? photo : photo.url;
}
